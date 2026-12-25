"""Direct partition enumeration and all crossings, including isolated optima."""

import unittest
from fractions import Fraction
from itertools import combinations, combinations_with_replacement, pairwise, product
from random import Random

from orderbatch import Choice, keep_counts, prices


def cases():
    # Every reach, every hit subset and every effective budget through n=3.
    for n in range(4):
        for r in combinations_with_replacement(range(1, n + 1), n):
            if any(i >= j for i, j in enumerate(r)):
                continue
            ends = [(i, j) for i, u in enumerate(r) for j in range(i + 1, u + 1)]
            g = i = 0
            while i < n:
                i = r[i]
                g += 1
            for accept in product((False, True), repeat=len(ends)):
                hits = {h for h, flag in zip(ends, accept, strict=True) if flag}
                for s in range(n - g + 1):
                    for w in product((0, 1, 4), repeat=n):
                        yield r, hits, w, s, 0, ((1, 0),)
    rng = Random(933937)
    for k in range(1500):
        n = rng.randint(2, 8)
        r = []
        for i in range(n):
            r.append(max(r[-1] if r else 0, rng.randrange(i + 1, n + 1)))
        hits = {
            (i, j)
            for i, u in enumerate(r)
            for j in range(i + 1, u + 1)
            if rng.randrange(5) < 2
        }
        w = [rng.randrange(16) for _ in r]
        yield (
            tuple(r),
            hits,
            tuple(w),
            rng.randrange(n + 1),
            rng.randrange(6),
            (((1, 0), (2, 5), (4, 1)) if k % 2 else ((1, 0),)),
        )


def partition(r, hits, w, s, setup, steps, test_ties=False):
    allp = []

    def visit(i, c, z, e):
        if i == len(r):
            allp.append((c, z, e))
            return
        for j in range(i + 1, r[i] + 1):
            charge = (
                setup
                + sum(w[i:j])
                + next(v for start, v in reversed(steps) if start <= j - i)
            )
            use = (i, j) not in hits
            visit(j, c + int(use), z + charge * use, e + (j,))

    visit(0, 0, 0, ())
    limit = s + min(len(e) for c, z, e in allp)
    if test_ties:
        x = min((c, len(e), z, tuple(-i for i in e)) for c, z, e in allp if len(e) <= limit)
        assert keep_counts(r, hits, w, s, setup, steps) == Choice(
            x[2], x[0], tuple(-i for i in x[3])
        )
    best = {}
    for c, z, e in allp:
        if len(e) <= limit:
            val = (z, len(e), tuple(-i for i in e))
            if c not in best or val < best[c]:
                best[c] = val
    return [Choice(z, c, tuple(-i for i in e)) for c, (z, n, e) in best.items()]


def run():
    tests = states = isolated = 0
    for args in cases():
        a = prices(*args)
        candidates = partition(*args, test_ties=True)
        cross = {Fraction(0)}
        for x, y in combinations(candidates, 2):
            t = Fraction(y.volume - x.volume, x.calls - y.calls)
            if t >= 0:
                cross.add(t)
        xp = sorted(cross)
        sample = sorted(cross | {(x + y) / 2 for x, y in pairwise(xp)} | {xp[-1] + 1})
        winners = []
        for x in sample:
            win = min(
                candidates,
                key=lambda v: (v.cost(x), len(v.ends), tuple(-j for j in v.ends)),
            )
            assert win == a.lookup(x), (x, args, win, a)
            tests += 1
            winners.append(win)
        knots = [Fraction(0)] + [
            sample[i]
            for i in range(2, len(sample) - 1, 2)
            if winners[i - 1] != winners[i + 1]
        ]
        assert tuple(knots) == a.nodes, (winners, sample, args, knots, a)
        states += 1
        for j in range(1, len(a.nodes)):
            if a.at[j] not in (a.after[j - 1], a.after[j]):
                isolated += 1
    return states, tests, isolated


class PriceEnumeration(unittest.TestCase):
    def test_breakpoints_and_open_intervals(self):
        if not __debug__:
            self.fail("enumeration checks require Python assertions")
        states, checks, _ = run()
        self.assertEqual((states, checks), (10543, 21492))


if __name__ == "__main__":
    unittest.main()
