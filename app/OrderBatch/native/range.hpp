// Linear work per layer, O(n) scores and one end per position and layer.
// Dense counterpart of ob::solve. All hits are positive integer savings
// relative to a fresh partition, net of any fixed reuse price.
#pragma once
#include "ordered.hpp"
namespace ob {
inline Answer range(const vector<int>& r, const vector<Hit>& hits, Cost lambda, int slack,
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
    vector<int> head(n, -1), prev(hits.size());
    for (int z = 0; z < int(hits.size()); ++z) {
        const auto& h = hits[z];
        if (h.a < 0 || h.a >= n || h.b <= h.a || h.b > r[h.a] || h.saving <= 0 ||
            h.saving > 100000000000LL)
            throw std::invalid_argument("bad saving or endpoint");
        prev[z] = head[h.a];
        head[h.a] = z;
    }
    // Same safe budget cap as the sparse implementation.
    int cap = n - d[0];
    {
        vector<int> card(n + 1);
        vector<Cost> credit(n + 1);
        for (int i = n - 1; i >= 0; --i) {
            card[i] = card[i + 1];
            credit[i] = credit[i + 1];
            for (int z = head[i]; z >= 0; z = prev[z]) {
                const auto& h = hits[z];
                card[i] = std::max(card[i], 1 + card[h.b]);
                credit[i] = std::max(credit[i], h.saving + credit[h.b]);
            }
        }
        cap = std::min(cap, 2 * card[0]);
        if (lambda)
            cap = int(std::min<Cost>(cap, (credit[0] - 1) / lambda));
    }
    const int s = std::min(slack, cap);
    struct Score {
        Cost cost;
        int groups;
    };
    vector<Score> cur(n + 1), old(n + 1);
    vector<int> pref(n + 1);
    vector<vector<int>> cuts;
    auto better = [](Score a, int j, Score b, int k) {
        if (a.cost != b.cost)
            return a.cost < b.cost;
        if (a.groups != b.groups)
            return a.groups < b.groups;
        return j > k;
    };
    auto sweep = [&](bool unrestricted, int t) {
        ++result.sweeps;
        cuts.emplace_back(n);
        auto& end = cuts.back();
        auto const& same = unrestricted ? cur : old;
        bool allow = unrestricted || t > 0;
        for (int b = n; b > 0;) {
            // [a,b) is one distance run. Every r[i] is in the next run.
            int a = b - 1;
            while (a > 0 && d[a - 1] == d[b - 1])
                --a;
            int first = b;
            pref[b] = b;
            for (int j = b + 1; j <= r[b - 1]; ++j) {
                if (better(cur[j], j, cur[first], first))
                    first = j;
                pref[j] = first;
            }
            int last = -1;
            for (int i = b - 1; i >= a; --i) {
                int best = pref[r[i]];
                Score val = cur[best];
                if (allow && last >= 0 && better(same[last], last, val, best)) {
                    best = last;
                    val = same[last];
                }
                for (int z = head[i]; z >= 0; z = prev[z]) {
                    const auto& h = hits[z];
                    if (h.b < b && !allow)
                        continue;
                    auto alt = (h.b < b ? same[h.b] : cur[h.b]);
                    alt.cost -= h.saving;
                    if (better(alt, h.b, val, best)) {
                        best = h.b;
                        val = alt;
                    }
                }
                cur[i] = {lambda + val.cost, 1 + val.groups};
                end[i] = best;
                if (allow && (last < 0 || better(same[i], i, same[last], last)))
                    last = i;
            }
            b = a;
        }
    };
    bool unbounded = false;
    if (probe && slack) {
        sweep(true, 0);
        result.threshold = cur[0].groups - d[0];
        if (result.threshold > cap)
            throw std::logic_error("cap too small");
        unbounded = result.threshold <= slack;
        if (!unbounded)
            cuts.clear();
    }
    if (!unbounded) {
        if (Cost(n) * (s + 1) > 16000000)
            throw std::length_error("dense table too large");
        for (int t = 0; t <= s; ++t) {
            if (t)
                std::swap(cur, old);
            sweep(false, t);
        }
    }
    int t = unbounded ? 0 : s;
    result.delta = cur[0].cost - lambda * d[0];
    for (int i = 0; i < n;) {
        const int j = cuts[t][i];
        if (j <= i || j > r[i])
            throw std::logic_error("invalid traceback");
        if (!unbounded)
            t -= 1 + d[j] - d[i];
        if (t < 0)
            throw std::logic_error("negative remaining budget");
        result.ends.push_back(j);
        i = j;
    }
    if (int(result.ends.size()) != cur[0].groups || cur[0].groups > d[0] + slack)
        throw std::logic_error("nonconforming group count");
    return result;
}
} // namespace ob
