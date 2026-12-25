"""Public API boundaries and an executable cache-history counterexample."""

import csv
import gzip
import io
import tempfile
import unittest
from fractions import Fraction
from itertools import product
from pathlib import Path

from examples.history import replay
from orderbatch import (
    banded,
    evaluate,
    keep_counts,
    limits,
    occurrences,
    plan,
    prepare,
    prices,
)
from orderbatch.reader import lines


class Histories(unittest.TestCase):
    def test_competing_histories(self):
        for w, s, t in product((2, 3, 4, 16), (0, 1, 2, 32), (1, 2, 5)):
            args = dict(depth=w, slack=s, cycles=t)
            with self.subTest(**args):
                self.assertEqual(replay("ABD", by_size=False, **args)[1], 10)
                self.assertEqual(
                    replay("ABD", by_size=True, **args)[1], 9 + (2 if s == 0 else 1) * t
                )
                self.assertEqual(replay("BCD", by_size=False, **args)[0], 4 + t)
                self.assertEqual(replay("BCD", by_size=True, **args)[0], 4)


class Boundaries(unittest.TestCase):
    def test_bad_endpoints_are_not_lost_in_deduplication(self):
        for method in (prices, keep_counts):
            for hit in [(False, 1), (0, True), (0, 2), (-1, 1), (0, 1, 9)]:
                with (
                    self.subTest(method=method.__name__, hit=hit),
                    self.assertRaises(ValueError),
                ):
                    method([1], [(0, 1), hit], [3])

    def test_offers_share_validation_across_solvers(self):
        for method in (banded, prepare):
            for bad in [(0, 1, False), (1, 0), (-1, 1), (1, 3), (1, 1), (1,), (0, True)]:
                with (
                    self.subTest(method=method.__name__, bad=bad),
                    self.assertRaises(ValueError),
                ):
                    method([2, 2], [bad])
        for method in (prices, keep_counts, banded):
            for bands in [(), ((0, 1),), ((1, 0), (1, 5)), ((1, 0), (3, -1)), ((1, True),)]:
                with self.assertRaises(ValueError):
                    method([2, 2], [], weights=[1, 2], bands=bands)

    def test_invalid_or_fractional_prices(self):
        result = prices((2, 2), [(0, 1)], (1, 3))
        for x in (-1, False, 0.5, Fraction(-1, 2)):
            with self.assertRaises(ValueError):
                result.lookup(x)
        self.assertEqual(result.lookup(Fraction(1, 2)).cost(Fraction(1, 2)), Fraction(7, 2))

    def test_required_nonnegative_integers_for_limits(self):
        for sizes, cap in [([], True), ([False], None), ([], -1), ([2], 1)]:
            with self.assertRaises(ValueError):
                limits(sizes, volume=cap)
        self.assertEqual(limits([0, 0, 0], volume=0), (3, 3, 3))
        self.assertEqual(limits(iter((0, 3, 0)), count=2, volume=3), (2, 3, 3))

    def test_repeated_patterns_and_priced_ties(self):
        r = limits([1] * 4, count=2)
        hits = occurrences("AAAA", r, [tuple("AA"), tuple("AA")])
        self.assertEqual(hits, ((0, 2), (1, 3), (2, 4)))
        p = prepare(r, hits)
        self.assertEqual(plan(p).ends, (2, 4))
        self.assertEqual(evaluate(p, iter((2, 4))), 0)
        self.assertEqual(plan(p, method="dense").ends, plan(p, method="bounded").ends)


class IndexChecks(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file = Path(folder.name) / "segments.gz"

    def write(self, records):
        index = io.StringIO()
        writer = csv.writer(index)
        writer.writerow(("end_line", "end_raw", "end_gzip"))
        data = b""
        count = raw = 0
        for record in records:
            data += gzip.compress(record)
            count += record.count(b"\n") + int(bool(record) and not record.endswith(b"\n"))
            raw += len(record)
            writer.writerow((count, raw, len(data)))
        self.file.write_bytes(data)
        self.file.with_suffix(".csv").write_text(index.getvalue(), encoding="ascii")

    def test_endpoints(self):
        self.write((b"a\r\nb\n", b"\nc\n", b"d"))
        self.assertEqual(lines(self.file, 1, 5), b"b\n\nc\nd")
        self.assertEqual(lines(self.file, 5, 5), b"")
        for a, b in [(-1, 0), (2, 1), (5, 6)]:
            with self.assertRaises(IndexError):
                lines(self.file, a, b)
        with self.assertRaises(TypeError):
            lines(self.file, 0, True)

    def test_invalid_partial_members(self):
        for values in ((b"", b"item\n"), (b"one", b"two\n")):
            self.write(values)
            with self.assertRaises(ValueError):
                lines(self.file, 0, 1)

    def test_invalid_index(self):
        for template in [
            "",
            "end_line,end_raw,end_gzip\n1,1,\n",
            "unknown,values\n1,2\n",
            "end_line,end_raw,end_gzip\n1,2,1\n",
        ]:
            self.write((b"a\n",))
            self.file.with_suffix(".csv").write_text(template, encoding="ascii")
            with self.assertRaises(ValueError):
                lines(self.file, 0, 1)
