// Sparse exact reconstruction given a nondecreasing reach vector and positive savings.
// The caller computes prices. No sorting, hashing, storage or compression here.
#pragma once
#include <algorithm>
#include <array>
#include <cstdint>
#include <limits>
#include <stdexcept>
#include <vector>

namespace ob {
using std::vector;
using Cost = std::int64_t;
struct Hit {
    int a, b;
    Cost saving;
};
struct Answer {
    vector<int> ends;
    Cost delta = 0; // relative to item volume + lambda * min_groups
    int threshold = -1, sweeps = 0, repairs = 0;
};
inline vector<int> fill(const vector<int>& r) {
    vector<int> ends;
    for (int a = 0; a < int(r.size());) {
        if (r[a] <= a || r[a] > int(r.size()))
            throw std::invalid_argument("invalid greedy successor");
        a = r[a];
        ends.push_back(a);
    }
    return ends;
}
inline vector<int> distance(const vector<int>& r) {
    const int n = int(r.size());
    vector<int> d(n + 1, 0);
    for (int a = n - 1; a >= 0; --a) {
        if (r[a] <= a || r[a] > n || (a && r[a] < r[a - 1]))
            throw std::invalid_argument("infeasible or decreasing reach");
        d[a] = 1 + d[r[a]];
    }
    return d;
}

inline Answer solve(const vector<int>& r, const vector<Hit>& hits, Cost lambda, int slack,
                    bool probe = true) {
    if (r.size() > 4000000 || hits.size() > 10000000 || lambda < 0 || lambda > 1000000000 ||
        slack < 0 || slack > 256)
        throw std::invalid_argument("unsupported dimensions");
    const int n = int(r.size());
    const auto d = distance(r);
    Answer result;
    if (hits.empty()) {
        result.ends = fill(r);
        result.threshold = 0;
        return result;
    }
    vector<int> head(n, -1), prev(hits.size()), id(n + 1, -1), phi(n + 1, 0), rank(n + 1, 0);
    int width = 1;
    id[0] = 0;
    for (int a = 0; a < n; ++a) {
        int old = phi[a];
        phi[a] = phi[r[a]];
        phi[r[a]] += std::max(1, old);
    }
    phi[n] = 0;
    for (int a = n - 1; a >= 0; --a)
        phi[a] += phi[r[a]];
    for (int z = 0; z < int(hits.size()); ++z) {
        const auto& h = hits[z];
        if (h.a < 0 || h.a >= n || h.b <= h.a || h.b > r[h.a] || h.saving <= 0 ||
            h.saving > 100000000000LL)
            throw std::invalid_argument("bad saving or endpoint");
        prev[z] = head[h.a];
        head[h.a] = z;
        if (id[h.b] < 0)
            id[h.b] = width++;
        rank[phi[h.a]] = 1;
    }
    for (int i = 1; i <= n; ++i)
        rank[i] += rank[i - 1];
    const int q = rank[n];
    struct Event {
        int hit, slot, e, key;
    };
    vector<Event> events;
    events.reserve(hits.size() + width);
    vector<int> card(n + 1);
    vector<Cost> credit(n + 1);
    for (int a = n; a >= 0; --a) {
        if (a < n) {
            card[a] = card[a + 1];
            credit[a] = credit[a + 1];
            for (int z = head[a]; z >= 0; z = prev[z]) {
                const auto& h = hits[z];
                card[a] = std::max(card[a], 1 + card[h.b]);
                credit[a] = std::max(credit[a], h.saving + credit[h.b]);
                events.push_back({z, id[h.b], 1 + d[h.b] - d[a], rank[phi[a]]});
            }
        }
        if (id[a] >= 0)
            events.push_back({-1, id[a], 0, rank[phi[a]]});
    }
    int cap = std::min(n - d[0], 2 * card[0]);
    if (lambda)
        cap = int(std::min<Cost>(cap, (credit[0] - 1) / lambda));
    const int s = std::min(cap, slack);
    using Score = std::array<Cost, 4>;
    const Score inf = {std::numeric_limits<Cost>::max() / 4, 0, 0, 0};
    const Score stop = {0, 0, -n, -n};
    vector<Score> paid(width, inf);
    vector<vector<Score>> table;
    auto sweep = [&](bool free_budget) {
        ++result.sweeps;
        vector<Score> bit(q + 1, inf), row(width, inf);
        Score all = inf;
        for (const auto& ev : events) {
            if (ev.hit >= 0) {
                if (!free_budget && ev.e && table.empty())
                    continue;
                const auto& h = hits[ev.hit];
                const auto& tail = (!free_budget && ev.e ? table.back() : row)[ev.slot];
                Score entry = {tail[0] + lambda * ev.e - h.saving, tail[1] + ev.e, -h.a, -h.b};
                all = std::min(all, entry);
                for (int j = ev.key; j <= q; j += j & -j) {
                    if (bit[j] <= entry)
                        break;
                    bit[j] = entry;
                }
            } else {
                Score extra = all;
                extra[0] += lambda;
                ++extra[1];
                Score best = std::min(stop, free_budget ? extra : paid[ev.slot]);
                if (!free_budget)
                    paid[ev.slot] = extra;
                for (int j = ev.key; j > 0; j -= j & -j)
                    best = std::min(best, bit[j]);
                row[ev.slot] = best;
            }
        }
        return row;
    };
    bool unbounded = false;
    if (probe && slack) {
        auto row = sweep(true);
        result.threshold = int(row[0][1]);
        if (result.threshold > cap)
            throw std::logic_error("cap too small");
        if (result.threshold <= slack) {
            table.push_back(std::move(row));
            unbounded = true;
        }
    }
    if (!unbounded) {
        if (Cost(width) * (s + 1) > 16000000)
            throw std::length_error("sparse state table too large");
        for (int t = 0; t <= s; ++t)
            table.push_back(sweep(false));
    }
    int t = unbounded ? 0 : s;
    result.delta = table[t][0][0];
    const int total = d[0] + int(table[t][0][1]);
    for (int start = 0; start < n;) {
        const Score record = table[t][id[start]];
        int a = -int(record[2]), b = -int(record[3]);
        int u = start;
        while (u < a && r[u] <= a) {
            u = r[u];
            result.ends.push_back(u);
        }
        if (a == n)
            break;
        if (u < a) {
            int far = a;
            for (int z = head[u]; z >= 0; z = prev[z]) {
                const auto& h = hits[z];
                int e = 1 + d[h.b] - d[u];
                if (h.b <= far || (!unbounded && e > t))
                    continue;
                const auto& tail = table[unbounded ? 0 : t - e][id[h.b]];
                if (tail[0] + lambda * e - h.saving == record[0] && tail[1] + e == record[1])
                    far = h.b;
            }
            if (far > a) {
                a = u;
                b = far;
                ++result.repairs;
            }
        }
        if (u < a)
            result.ends.push_back(a);
        result.ends.push_back(b);
        if (!unbounded)
            t -= int(phi[start] < phi[a]) + 1 + d[b] - d[a];
        if (t < 0 || b <= start || b > n)
            throw std::logic_error("invalid backtrack");
        start = b;
    }
    if (int(result.ends.size()) != total || total > d[0] + slack)
        throw std::logic_error("nonconforming group count");
    return result;
}
} // namespace ob
