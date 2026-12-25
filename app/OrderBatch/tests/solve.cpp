// Pipe for cross-runtime tests. Input consists of small generated integer fixtures.
#include "../native/range.hpp"
#include <iostream>
int main() {
    int n, m, s, lam;
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    while (std::cin >> n >> m >> s >> lam) {
        if (n < 0 || n > 500 || m < 0 || m > 50000)
            return 2;
        std::vector<int> r(n);
        std::vector<ob::Hit> h(m);
        for (int& x : r)
            std::cin >> x;
        for (auto& x : h)
            std::cin >> x.a >> x.b >> x.saving;
        if (!std::cin)
            return 3;
        auto result = ob::solve(r, h, lam, s);
        auto check = ob::solve(r, h, lam, s, false);
        if (check.ends != result.ends || check.delta != result.delta)
            return 4;
        auto dense = ob::range(r, h, lam, s);
        auto plain = ob::range(r, h, lam, s, false);
        if (dense.delta != result.delta || dense.ends != result.ends ||
            dense.threshold != result.threshold || dense.sweeps != result.sweeps ||
            plain.ends != result.ends || plain.delta != result.delta)
            return 5;
        std::cout << result.delta << ' ' << result.threshold;
        for (int a : result.ends)
            std::cout << ' ' << a;
        std::cout << '\n';
    }
}
