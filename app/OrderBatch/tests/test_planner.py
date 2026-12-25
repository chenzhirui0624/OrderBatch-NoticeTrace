import csv
import gzip
import io
import shutil
import subprocess
import tempfile
import unittest
from functools import lru_cache
from pathlib import Path
from random import Random

from orderbatch import banded, evaluate, greedy, limits, occurrences, plan, prepare
from orderbatch.reader import lines

here = Path(__file__).resolve().parents[1]


def absolute(r, w, lam, offers, s, steps=((1, 0),)):
    """Oracle using absolute slots and a full lexicographic suffix, no excess layers."""
    n = len(r)
    prices = {}
    for a, b, c in offers:
        if (a, b) not in prices or prices[a, b] > c:
            prices[a, b] = c

    @lru_cache(None)
    def answer(i, left):
        if i == n:
            return 0, 0, ()
        if not left:
            return None
        best = None
        for j in range(i + 1, r[i] + 1):
            child = answer(j, left - 1)
            if child is None:
                continue
            band = next(c for k, c in reversed(steps) if k <= j - i)
            full = lam + sum(w[i:j]) + band
            val = (
                min(full, prices.get((i, j), full)) + child[0],
                1 + child[1],
                (-j,) + child[2],
            )
            if best is None or val < best:
                best = val
        return best

    earliest = next(k for k in range(n + 1) if answer(0, k) is not None)
    a = answer(0, earliest + s)
    return (a[0], tuple(-j for j in a[2])), answer(0, n)[1] - earliest


def generated(count):
    g = Random(2112093)
    for _ in range(count):
        n = g.randrange(0, 17)
        r = []
        for a in range(n):
            r.append(max(r[-1] if r else 0, g.randrange(a + 1, n + 1)))
        s = g.randrange(n + 5)
        w = [g.randrange(22) for _ in range(n)]
        lam = g.randrange(8)
        h = []
        for _ in range(g.randrange(3 * n + 1)):
            i = g.randrange(n)
            j = g.randrange(i + 1, r[i] + 1)
            h.append((i, j, g.randint(0, sum(w[i:j]) + lam + 2)))
        yield r, w, lam, h, s


class Algorithm(unittest.TestCase):
    def test_sharpness(self):
        for L in range(1, 24):
            n = 2 * L + 1
            r = (n,) * n
            h = [(i, i + 1) for i in range(1, n, 2)]
            p = prepare(r, h, weights=[1] * n, setup=0)
            self.assertEqual((p.cap, p.max_disjoint, p.max_saving), (2 * L, L, L))
            y = plan(p, n)
            self.assertEqual(y.ends, tuple(range(1, n + 1)))
            self.assertEqual(y.threshold, 2 * L)
            self.assertEqual(y.passes, 1)
            self.assertGreater(plan(p, 2 * L - 1).cost, y.cost)

    def test_plateau(self):
        p = prepare([3, 3, 3], [(1, 2)], setup=0, weights=(1, 9, 1))
        self.assertEqual([plan(p, s).cost for s in range(4)], [11, 11, 2, 2])
        self.assertEqual(plan(p, 2).threshold, 2)

    def test_nonaffine(self):
        r = [2, 3, 3]
        self.assertEqual(greedy(r), (2, 3))
        self.assertEqual((9 + 1) ** 2 + 1**2, 101)
        self.assertEqual(9**2 + (1 + 1) ** 2, 85)
        # No reuse. Step at length 2 can break a tie even when group count agrees.
        self.assertEqual(banded([3, 4, 4, 4], bands=[(1, 0), (3, 1)], slack=0).ends, (2, 4))

    def test_overlap_canonical(self):
        q = prepare([2, 3, 3], [(0, 2), (1, 3)])
        y = plan(q, 0)
        self.assertEqual((y.ends, y.repairs, y.cost), ((2, 3), 1, 1))

    def test_tie_no_credit(self):
        x = prepare([2, 3, 3], [(0, 1, 99), (0, 1, 2), (0, 1, 1)])
        self.assertEqual((x.matches, x.cap), (0, 0))
        self.assertEqual((plan(x, 10).ends, plan(x, 10).cost), ((2, 3), 2))

    def test_duplicate_price(self):
        p = prepare([3] * 3, [(0, 3, 40), (0, 3, 3), (0, 3, 6)], weights=[15, 7, 4])
        self.assertEqual(plan(p).cost, 3)
        self.assertEqual(p.matches, 1)
        self.assertEqual(
            banded([3] * 3, [(0, 3, 40), (0, 3, 3)], weights=[15, 7, 4]).cost, 3
        )

    def test_huge_integer(self):
        huge = 10**80
        p = prepare([4] * 4, [(1, 3, 4)], setup=0, weights=[huge] * 4)
        self.assertEqual(plan(p, 2).cost, 2 * huge + 4)

    def test_empty(self):
        for name in ["sparse", "bounded", "dense"]:
            self.assertEqual(plan(prepare([]), 5, method=name).ends, ())
        self.assertEqual(evaluate(prepare([]), []), 0)
        self.assertEqual(banded([], []).ends, ())
        self.assertEqual(limits((), volume=0), ())

    def test_order_repeats(self):
        x = (7, 1, 7, 1, 7)
        h = [(7, 1, 7), (1, 7), (7, 1, 7), (11,)]
        self.assertEqual(
            sorted(occurrences(x, [5] * 5, h)), [(0, 3), (1, 3), (2, 5), (3, 5)]
        )
        self.assertEqual(sorted(occurrences(x, [1, 3, 4, 5, 5], h)), [(1, 3), (3, 5)])

    def test_bad_input(self):
        for r in [[0], [1, 1], [2, 2, 2], [4], [True], [3, 2, 3]]:
            for obj in [prepare, greedy, banded]:
                with self.assertRaises(ValueError):
                    obj(r)
        for h in [[(0, 2)], [(0,)], [(0, 1, -3)], [(False, 1)]]:
            for obj in [prepare, banded]:
                with self.assertRaises(ValueError):
                    obj([1], h)
        for k in [[], [(2, 3)], [(1, 1), (1, 4)], [(1, -1)]]:
            with self.assertRaises(ValueError):
                banded([1], bands=k)
        for kw in [dict(weights=[]), dict(weights=[-1]), dict(setup=-1)]:
            with self.assertRaises(ValueError):
                prepare([1], **kw)
        with self.assertRaises(ValueError):
            plan(prepare([1]), -1)
        with self.assertRaises(ValueError):
            plan(prepare([1]), method="x")
        with self.assertRaises(ValueError):
            limits([1], volume=0)
        with self.assertRaises(ValueError):
            limits([1], count=0)
        with self.assertRaises(ValueError):
            occurrences([1], [], [])
        with self.assertRaises(ValueError):
            occurrences([1], [1], [()])
        for ends in [[], [0], [2], [1, 1]]:
            with self.assertRaises(ValueError):
                evaluate(prepare([1]), ends)

    def test_random_limits_and_matches(self):
        g = Random(27)
        for _ in range(400):
            n = g.randint(1, 31)
            x = tuple(g.randrange(4) for _ in range(n))
            w = [g.randrange(9) for _ in x]
            cap = g.randrange(8, 55)
            size = g.randrange(1, 20)
            r = limits(w, count=size, volume=cap)
            self.assertEqual(
                tuple(
                    max(j for j in range(i + 1, min(n, i + size) + 1) if sum(w[i:j]) <= cap)
                    for i in range(n)
                ),
                r,
            )
            cache = set()
            for i in range(n):
                cache.add(x[i : g.randrange(i + 1, n + 1)])
            hits = sorted(occurrences(x, r, list(cache)))
            self.assertEqual(
                hits,
                [
                    (i, j)
                    for i in range(n)
                    for j in range(i + 1, r[i] + 1)
                    if x[i:j] in cache
                ],
            )

    def test_random_absolute(self):
        steps = [(1, 4), (2, 0), (5, 7), (8, 2)]
        for r, w, lam, h, s in generated(3200):
            expected, threshold = absolute(r, w, lam, h, s)
            p = prepare(r, h, weights=w, setup=lam)
            self.assertLessEqual(threshold, p.cap)
            if s > 0:
                self.assertEqual(plan(p, s).threshold, threshold)
            for k in ["sparse", "bounded", "dense"]:
                ans = plan(p, s, method=k)
                self.assertEqual((ans.cost, ans.ends), expected)
                self.assertEqual(evaluate(p, ans.ends), ans.cost)
            z = banded(r, h, setup=lam, weights=w, bands=steps, slack=s)
            self.assertEqual((z.cost, z.ends), absolute(r, w, lam, h, s, steps)[0])


class Compiler(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="ob-check ")
        cls.d = Path(cls.tmp.name)
        driver = shutil.which("clang++") or shutil.which("g++")
        if not driver:
            raise RuntimeError("Need a C++17 compiler")
        for unit, target, lib in [
            ("native/ordergz.cpp", "gz", ["-lz"]),
            ("tests/solve.cpp", "check", []),
        ]:
            subprocess.run(
                [
                    driver,
                    "-std=c++17",
                    "-O2",
                    "-Wpedantic",
                    "-Wall",
                    "-Wextra",
                    str(here / unit),
                    "-o",
                    str(cls.d / target),
                ]
                + lib,
                check=True,
            )

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_cross_runtime(self):
        stream = io.StringIO()
        saved = []
        for r, w, lam, h, s in generated(5000):
            p = prepare(r, h, weights=w, setup=lam)
            z = plan(p, s)
            print(len(r), p.matches, s, lam, file=stream)
            print(*r, file=stream)
            for a, edges in enumerate(p.edge):
                for b, v in edges:
                    print(a, b, v, file=stream)
            saved.append(
                (
                    z.cost - p.volume - lam * p.distance[0],
                    -1 if z.threshold is None else z.threshold,
                    *z.ends,
                )
            )
        out = subprocess.check_output(
            [str(self.d / "check")], input=stream.getvalue().encode(), timeout=30
        )
        self.assertEqual(saved, [tuple(map(int, row.split())) for row in out.splitlines()])

    def test_command_line_switches(self):
        exe = str(self.d / "gz")
        self.assertIn("0.1.1", subprocess.check_output([exe, "--version"], text=True))
        self.assertIn("--solver", subprocess.check_output([exe, "--help"], text=True))
        files = []
        for j, body in enumerate((b"A\nB\n", b"B\nC\n", b"A\nB\nC\n", b"A\nB\nD\nC\n")):
            path = self.d / f"example {j}.txt"
            path.write_bytes(body)
            files.append(str(path))
        for policy in ("count", "volume"):
            reference = None
            for solver in ("range", "sparse"):
                for probe in (False, True):
                    dest = self.d / f"{policy}_{solver}_{int(probe)}"
                    options = ["--solver", solver]
                    if not probe:
                        options.append("--no-probe")
                    rows = subprocess.check_output(
                        [exe, *options, policy, "4", "2", "2", str(dest), *files], text=True
                    )
                    values = list(csv.DictReader(io.StringIO(rows)))
                    self.assertEqual(values[2]["matches"], "2")
                    self.assertEqual(values[2]["calls"], "1")
                    self.assertEqual(values[2]["threshold"] == "-1", not probe)
                    content = {f.name: f.read_bytes() for f in dest.iterdir()}
                    if reference is None:
                        reference = content
                    self.assertEqual(content, reference)

    def test_invalid_command_preserves_output_path(self):
        exe = str(self.d / "gz")
        src = self.d / "valid.txt"
        src.write_bytes(b"record\n")
        out = self.d / "invalid"
        for options in [
            ("--solver", "unknown", "volume"),
            ("--no-probe", "fill"),
            ("--solver", "range", "local"),
            ("--solver", "sparse", "--solver", "range", "volume"),
            ("--no-probe", "--no-probe", "count"),
            ("unknown",),
        ]:
            with self.subTest(options=options):
                run = subprocess.run(
                    [exe, *options, "12", "1", "1", str(out), str(src)], capture_output=True
                )
                self.assertNotEqual(run.returncode, 0)
                self.assertFalse(out.exists())
        run = subprocess.run(
            [exe, "count", "12", "1", "1", str(out), str(src), str(self.d / "absent")],
            capture_output=True,
        )
        self.assertNotEqual(run.returncode, 0)
        self.assertFalse(out.exists())

    def test_files(self):
        samples = [
            b"",
            b"x",
            b"x\r\n\nbaz\n\x00" + b"A" * 1000,
            b"\n\n\n\n",
            b"\n\n\n\n",
            b"a\nb\nc\nd\ne\n",
            b"a\nb\ne\nc\nd\ne\n",
            b"a\nb\ne\nc\nd\ne\n",
            b"",
        ]
        filenames = []
        for j, data in enumerate(samples):
            fn = self.d / f"raw {j}.txt"
            fn.write_bytes(data)
            filenames.append(str(fn))
        for k in ["count", "volume", "local", "landmark", "fill", "single"]:
            dest = self.d / k
            cmd = [str(self.d / "gz"), k, "5", "2", "2", str(dest), *filenames]
            subprocess.check_output(cmd)
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            for j, raw in enumerate(samples):
                path = dest / f"{j}.gz"
                self.assertEqual(gzip.decompress(path.read_bytes()), raw)
                records = [g + b"\n" for g in raw.split(b"\n")[:-1]]
                if raw and not raw.endswith(b"\n"):
                    records.append(raw.split(b"\n")[-1])
                for i in range(len(records) + 1):
                    for z in range(i, len(records) + 1):
                        self.assertEqual(lines(path, i, z), b"".join(records[i:z]))
                with self.assertRaises(IndexError):
                    lines(path, 0, len(records) + 1)


if __name__ == "__main__":
    unittest.main()
