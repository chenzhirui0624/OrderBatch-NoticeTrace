import unittest
from itertools import combinations_with_replacement, pairwise, product

from orderbatch import plan, prepare, requirements


class Diagnostic(unittest.TestCase):
    def test_every_interval(self):
        for n in range(1, 8):
            for r in combinations_with_replacement(range(1, n + 1), n):
                if not all(i < b for i, b in enumerate(r)):
                    continue
                minimum = {}
                for mask in product((False, True), repeat=n - 1):
                    cuts = (0,) + tuple(j + 1 for j, ok in enumerate(mask) if ok) + (n,)
                    edges = tuple(pairwise(cuts))
                    if any(j > r[i] for i, j in edges):
                        continue
                    for h in edges:
                        minimum[h] = min(minimum.get(h, n + 1), len(edges))
                d = min(minimum.values())
                p = prepare(r, minimum.keys())
                asc = {(a, b): e for a, b, e in requirements(p)}
                self.assertEqual(asc, {k: v - d for k, v in minimum.items()})
                self.assertLessEqual(max(asc.values()), 2)

    def test_budget_filter(self):
        for weights in [(1, 9, 1), (1, 0, 0), (3, 2, 6)]:
            p = prepare([3, 3, 3], [(1, 2), (0, 3, 43)], weights=weights, setup=0)
            for s in range(3):
                prev = [(a, b) for a, b, e in requirements(p) if e <= s]
                new = prepare(p.reach, prev, weights=weights, setup=0)
                self.assertEqual(plan(p, s).ends, plan(new, s).ends)
