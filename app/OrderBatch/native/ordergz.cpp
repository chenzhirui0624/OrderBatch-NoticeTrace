// Build indexed gzip files across revisions. See docs/writer.md for limits.
#include "range.hpp"
#include <charconv>
#include <chrono>
#include <filesystem>
#include <fstream>
#include <functional>
#include <iostream>
#include <map>
#include <memory>
#include <sstream>
#include <string>
#include <string_view>
#include <unordered_map>
#include <utility>
#include <zlib.h>

namespace {
namespace fs = std::filesystem;
using std::string;
using std::string_view;
using std::vector;
using Clock = std::chrono::steady_clock;
using ob::Hit;
constexpr int max_bytes = 256 * 1024 * 1024;
constexpr int max_records = 4000000;

int number(string_view s, int lo, int hi) {
    int x = 0;
    auto p = std::from_chars(s.data(), s.data() + s.size(), x);
    if (p.ec != std::errc() || p.ptr != s.data() + s.size() || x < lo || x > hi)
        throw std::invalid_argument("invalid numeric option");
    return x;
}
string read_file(const fs::path& p) {
    if (!fs::is_regular_file(p))
        throw std::invalid_argument("expected a regular input file");
    auto len = fs::file_size(p);
    if (len > max_bytes)
        throw std::length_error("input exceeds 256 MiB");
    string out(len, '\0');
    std::ifstream f(p, std::ios::binary);
    if (!f.read(out.data(), std::streamsize(len)) || f.peek() != std::char_traits<char>::eof())
        throw std::runtime_error("failed to read a stable file");
    return out;
}
void write_file(const fs::path& p, string_view bytes) {
    std::ofstream f(p, std::ios::binary);
    f.exceptions(std::ios::failbit | std::ios::badbit);
    f.write(bytes.data(), std::streamsize(bytes.size()));
    f.close();
}
string member(string_view input) {
    z_stream z{};
    if (deflateInit2(&z, 6, Z_DEFLATED, 15 + 16, 8, Z_DEFAULT_STRATEGY) != Z_OK)
        throw std::runtime_error("deflateInit2 failed");
    struct End {
        z_stream* s;
        ~End() { deflateEnd(s); }
    } end{&z};
    string out(deflateBound(&z, uLong(input.size())), '\0');
    z.next_in = reinterpret_cast<Bytef*>(const_cast<char*>(input.data()));
    z.avail_in = uInt(input.size());
    z.next_out = reinterpret_cast<Bytef*>(out.data());
    z.avail_out = uInt(out.size());
    if (deflate(&z, Z_FINISH) != Z_STREAM_END || z.avail_in != 0)
        throw std::runtime_error("incomplete gzip member");
    out.resize(z.total_out);
    return out;
}

struct Stored {
    int rows, used;
    string gzip;
};
// The input and the table keys own all bytes referenced by transient views.
using Cache = std::map<string, Stored, std::less<>>;
struct Records {
    string_view raw;
    vector<int> pos{0};
    vector<int> r;
    int n;
    explicit Records(string_view buf, int limit) : raw(buf) {
        size_t a = 0;
        while (a < raw.size()) {
            const auto z = raw.find('\n', a);
            a = z == string_view::npos ? raw.size() : z + 1;
            if (int(pos.size()) > max_records)
                throw std::length_error("too many lines");
            pos.push_back(int(a));
        }
        n = int(pos.size()) - 1;
        r.reserve(n);
        for (int i = 0, j = 0; i < n; ++i) {
            j = std::max(j, i + 1); // an oversize line occupies one member
            while (j < n && pos[j + 1] - pos[i] <= limit)
                ++j;
            r.push_back(j);
        }
    }
    string_view part(int a, int b) const { return raw.substr(pos[a], pos[b] - pos[a]); }
    vector<Hit> find(const Cache& cache, bool bytes) const {
        struct Pattern {
            string_view key;
            int rows;
        };
        std::unordered_map<string_view, vector<Pattern>> byfirst;
        for (const auto& [k, f] : cache) {
            string_view key(k);
            auto z = key.find('\n');
            auto first = z == string_view::npos ? key : key.substr(0, z + 1);
            byfirst[first].push_back({key, f.rows});
        }
        vector<Hit> out;
        if (byfirst.empty())
            return out;
        for (int a = 0; a < n; ++a) {
            auto it = byfirst.find(part(a, a + 1));
            if (it == byfirst.end())
                continue;
            for (auto pat : it->second) {
                int b = a + pat.rows;
                if (b <= r[a] && part(a, b) == pat.key) {
                    if (out.size() >= 10000000)
                        throw std::length_error("too many matching intervals");
                    out.push_back({a, b, bytes ? pos[b] - pos[a] : 1});
                }
            }
        }
        return out;
    }
    vector<int> landmark(int slack) const {
        const auto d = ob::distance(r);
        vector<int> out;
        int slots = d[0] + slack;
        for (int at = 0; at < n; --slots) {
            int b = r[at];
            if (b < n) {
                auto minimum = std::numeric_limits<uLong>::max();
                for (int z = b; z >= at + (r[at] - at + 1) / 2 && d[z] < slots; --z) {
                    auto k = part(z - 1, z);
                    uLong code =
                        crc32(0, reinterpret_cast<const Bytef*>(k.data()), uInt(k.size()));
                    if (code < minimum) {
                        b = z;
                        minimum = code;
                    }
                }
            }
            out.push_back(b);
            at = b;
        }
        return out;
    }
    vector<int> local(const vector<Hit>& hits, int slack) const {
        const auto d = ob::distance(r);
        vector<int> best(n), out;
        for (const auto& h : hits)
            best[h.a] = std::max(best[h.a], h.b);
        for (int at = 0; at < n;) {
            int slots = d[0] + slack - int(out.size());
            int end = r[at];
            for (int a = at; a < n && a <= r[at]; ++a) {
                if (best[a] && 1 + (a != at) + d[best[a]] <= slots) {
                    if (a != at)
                        out.push_back(a);
                    end = best[a];
                    break;
                }
            }
            out.push_back(end);
            at = end;
        }
        return out;
    }
};

struct Writer {
    string mode;
    int limit, depth, slack;
    bool dense, probe;
    Cache cache;
    Writer(string m, int k, int w, int s, bool use_range, bool try_unrestricted)
        : mode(std::move(m)), limit(k), depth(w), slack(s), dense(use_range),
          probe(try_unrestricted) {}
    void run(int t, const fs::path& source, const fs::path& dest) {
        auto start = Clock::now();
        const string input = read_file(source);
        auto loaded = Clock::now();
        const bool one = mode == "single" || input.empty();
        std::unique_ptr<Records> rows;
        vector<int> cuts;
        int sweep = 0, fix = 0, threshold = -1, nhits = -1;
        if (!one) {
            rows = std::make_unique<Records>(input, limit);
            if (mode == "fill")
                cuts = ob::fill(rows->r);
            else if (mode == "landmark")
                cuts = rows->landmark(slack);
            else {
                const bool volume = mode == "volume";
                const auto hits = rows->find(cache, volume);
                nhits = int(hits.size());
                if (mode == "local")
                    cuts = rows->local(hits, slack);
                else {
                    const auto solver = dense ? ob::range : ob::solve;
                    auto plan = solver(rows->r, hits, volume ? 0 : 1, slack, probe);
                    cuts = std::move(plan.ends);
                    sweep = plan.sweeps;
                    fix = plan.repairs;
                    threshold = plan.threshold;
                }
            }
        } else {
            int last = int(std::count(input.begin(), input.end(), '\n'));
            if (!input.empty() && input.back() != '\n')
                ++last;
            cuts.push_back(last);
        }
        auto planned = Clock::now();
        std::ostringstream index;
        index << "end_line,end_raw,end_gzip\n";
        string result;
        struct Pending {
            int at, end;
            size_t from, length;
        };
        vector<Pending> fresh;
        int a = 0, calls = 0;
        size_t volume = 0;
        // Freeze keys until all lookups in this snapshot have finished.
        for (int b : cuts) {
            string_view part = one ? string_view(input) : rows->part(a, b);
            auto it = one ? cache.end() : cache.find(part);
            if (it == cache.end()) {
                auto from = result.size();
                result += member(part);
                if (!one && depth)
                    fresh.push_back({a, b, from, result.size() - from});
                volume += part.size();
                ++calls;
            } else {
                result += it->second.gzip;
                it->second.used = t;
            }
            index << b << ',' << (one ? input.size() : size_t(rows->pos[b])) << ','
                  << result.size() << '\n';
            a = b;
        }
        for (auto it = cache.begin(); it != cache.end();) {
            if (it->second.used <= t - depth)
                it = cache.erase(it);
            else
                ++it;
        }
        for (auto f : fresh) {
            cache.try_emplace(string(rows->part(f.at, f.end)),
                              Stored{f.end - f.at, t, result.substr(f.from, f.length)});
        }
        size_t keys = 0, payload = 0;
        for (const auto& item : cache) {
            keys += item.first.size();
            payload += item.second.gzip.size();
        }
        string idx = index.str();
        auto assembled = Clock::now();
        const auto name = std::to_string(t);
        write_file(dest / (name + ".gz"), result);
        write_file(dest / (name + ".csv"), idx);
        auto done = Clock::now();
        auto dt = [](auto a, auto b) {
            return std::chrono::duration_cast<std::chrono::nanoseconds>(b - a).count();
        };
        std::cout << t << ',' << mode << ',' << input.size() << ',' << cuts.size() << ','
                  << calls << ',' << volume << ',' << result.size() << ',' << idx.size() << ','
                  << keys << ',' << payload << ',' << nhits << ',' << threshold << ',' << sweep
                  << ',' << fix << ',' << dt(start, loaded) << ',' << dt(loaded, planned) << ','
                  << dt(planned, assembled) << ',' << dt(assembled, done) << '\n';
    }
};
} // namespace
int main(int argc, char** argv) try {
    const char* usage = "usage: ordergz [--solver sparse|range] [--no-probe] "
                        "POLICY BYTE_LIMIT HISTORY SLACK NEW_DIRECTORY INPUT [INPUT ...]";
    if (argc == 2 && string_view(argv[1]) == "--help") {
        std::cout
            << usage
            << "\nPolicies: volume, count, local, landmark, fill, single.\n"
               "Use solver options with volume or count only. Defaults: sparse, probe on.\n";
        return 0;
    }
    if (argc == 2 && string_view(argv[1]) == "--version") {
        std::cout << "ordergz 0.1.1 / zlib " << zlibVersion() << '\n';
        return 0;
    }
    bool dense = false, probe = true, specified = false;
    int arg = 1;
    while (arg < argc && string_view(argv[arg]).substr(0, 2) == "--") {
        const string_view opt(argv[arg++]);
        if (opt == "--no-probe" && probe)
            probe = false;
        else if (opt == "--solver" && arg < argc && !specified) {
            specified = true;
            const string_view choice(argv[arg++]);
            if (choice == "range")
                dense = true;
            else if (choice != "sparse")
                throw std::invalid_argument("expected sparse or range");
        } else
            throw std::invalid_argument(usage);
    }
    if (argc - arg < 6)
        throw std::invalid_argument(usage);
    const string mode(argv[arg]);
    if (mode != "volume" && mode != "count") {
        if (mode != "local" && mode != "landmark" && mode != "single" && mode != "fill")
            throw std::invalid_argument("unknown policy");
        if (specified || !probe)
            throw std::invalid_argument("solver switches require volume or count");
    }
    Writer job(mode, number(argv[arg + 1], 1, max_bytes), number(argv[arg + 2], 0, 32),
               number(argv[arg + 3], 0, 256), dense, probe);
    const fs::path base(argv[arg + 4]);
    const int first = arg + 5;
    for (int i = first; i < argc; ++i)
        if (!fs::is_regular_file(argv[i]) || fs::file_size(argv[i]) > max_bytes)
            throw std::invalid_argument("expected regular inputs no larger than 256 MiB");
    if (!fs::create_directory(base))
        throw std::invalid_argument("output directory already exists");
    std::cout
        << "step,method,total,groups,calls,volume,emitted,index_bytes,raw_keys,stored,matches,"
        << "threshold,sweeps,repairs,read_ns,plan_ns,build_ns,write_ns\n";
    for (int i = first; i < argc; ++i)
        job.run(i - first, argv[i], base);
    return 0;
} catch (const std::exception& e) {
    std::cerr << "ordergz: " << e.what() << '\n';
    return 2;
}
