"""Checks for free-hit sensitivity, timestamp preservation and repeated positions."""

import unittest
from itertools import pairwise
from random import Random

from orderbatch import Window, limits, occurrences, plan, prepare


def solve(x, c, volume=False):
    w = [ord(v) - 64 for v in x]
    r = limits(w, count=2)
    h = occurrences(x, r, c)
    p = prepare(r, h, setup=0, weights=w) if volume else prepare(r, h)
    ends = plan(p, 2).ends
    return tuple(x[i:j] for i, j in pairwise((0,) + ends))


def part(stream, x, now):
    z = stream.quote(x, now)
    stream.commit(z)
    return z


class History(unittest.TestCase):
    def test_age(self):
        w = Window(solve, lifetime=30)
        a = part(w, "ABC", 10)
        b = part(w, "ABC", 40)
        self.assertTrue(b.reused_cuts)
        self.assertEqual(a.observed, b.observed)
        self.assertFalse(b.missing)
        c = part(w, "ABC", 41)
        self.assertFalse(c.reused_cuts)
        self.assertEqual(c.missing, c.groups)
        d = part(w, "ABC", 72)
        self.assertTrue(d.reused_cuts)
        self.assertEqual(d.missing, d.groups)
        self.assertEqual(d.observed, (72, 72))

    def test_overlap(self):
        w = Window(solve, depth=2)
        for t, v in enumerate(["AB", "BC", "ABC"]):
            part(w, v, t)
        final = part(w, "ABC", 4)
        self.assertTrue(final.reused_cuts)
        self.assertEqual(final.groups, (("A", "B"), ("C",)))

    def test_duplicate(self):
        w = Window(solve)
        part(w, "BA", 0)
        x = part(w, "ABAAB", 1)
        y = part(w, "ABAAB", 2)
        self.assertEqual(x.groups, (("A",), ("B", "A"), ("A", "B")))
        self.assertEqual(y.groups, (("A", "B"), ("A",), ("A", "B")))
        self.assertFalse(y.reused_cuts)
        self.assertFalse(y.missing)

    def test_discard(self):
        w = Window(solve)
        a = w.quote("A", 0)
        b = w.quote("AB", 1)
        w.commit(a)
        with self.assertRaises(ValueError):
            w.commit(b)
        with self.assertRaises(ValueError):
            w.commit(a)
        with self.assertRaises(ValueError):
            Window(solve).commit(a)
        p = part(w, "AB", 2)
        self.assertTrue(p.missing)
        with self.assertRaises(ValueError):
            w.quote("ABC", 1)
        with self.assertRaises(ValueError):
            Window(solve, depth=0)
        with self.assertRaises(ValueError):
            Window(solve, guard="bad")
        with self.assertRaises(ValueError):
            Window(lambda x, c: ()).quote("A", 2)

    def test_histories(self):
        rng = Random(81254)
        for volume in (False, True):
            for expiry in (None, 0, 3, 8):
                for depth in (1, 2, 5):
                    windows = [
                        Window(
                            lambda x, c, volume=volume: solve(x, c, volume),
                            lifetime=expiry,
                            depth=depth,
                            guard=k,
                        )
                        for k in ("never", "all", "same", "either", "surviving")
                    ]
                    x = ""
                    now = 0
                    for _ in range(400):
                        if rng.random() < 0.5:
                            x = "".join(rng.choices("ABCDEFG", k=rng.randrange(9)))
                            if rng.random() < 0.5:
                                x = "".join(sorted(set(x)))
                        now += rng.randrange(6)
                        rows = [part(w, x, now) for w in windows]
                        self.assertEqual(
                            len({(q.groups, q.hit, q.observed) for q in rows}), 1
                        )
                        self.assertEqual(
                            rows[3].reused_cuts, rows[1].reused_cuts or rows[2].reused_cuts
                        )
                        if rows[1].reused_cuts:
                            self.assertTrue(rows[-1].reused_cuts)
                        if rows[2].reused_cuts and len(x) == len(set(x)):
                            self.assertTrue(rows[-1].reused_cuts)


if __name__ == "__main__":
    unittest.main()
