"""Boundary tests for local HTML analysis and count-only replay."""

import csv
import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from noticetrace import history
from noticetrace.__main__ import main

S = "https://example.org/a/story"
A = Path(__file__).resolve().parents[1] / "examples/archive"
BASE = b"""<base href="/dir/"><base href="/else/"><p>Past 42,000. New 420,000<br>not 142,000 or 1,42,000 or 42,000.1. Reference <b>limit</b>.</p>
<noscript><p>42,000</p></noscript><template><style>p {}</style><p>420,000</p></template>
<script>let x="42,000"</script><a href="dest">x</a><a href=" ">y</a><a href="mailto:a@b">z</a><a href="http://[a">bad link</a>"""
NOW = b"<p>Estimate: 20 <i>units</i><br>reference limit. New 420,000. <p>A 420,000"
INDEX = history.INDEX
TAGS = [
    ("p", "number", "Prior", "42,000"),
    ("r", "number", "Revised", "420,000"),
    ("t", "phrase", "Phrase", "Reference Limit"),
    ("b", "href", "Button", "https://example.org/dir/dest"),
    ("n", "number", "New", "20"),
]


def write(p, fields, rows):
    with p.open("w", newline="", encoding="utf8") as f:
        csv.writer(f).writerows([fields, *rows])


class HistoryTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.records = []
        for k, body in enumerate([BASE, NOW], 1):
            filename = f"copy{k}.html"
            (self.root / filename).write_bytes(body)
            self.records.append(
                [
                    f"C{k}",
                    f"2024-02-{k:02}T00:00:00Z",
                    S,
                    S + str(k),
                    filename,
                    sha256(body).hexdigest(),
                ]
            )
        self.m = self.root / "log.csv"
        self.p = self.root / "tags.csv"
        self.data = self.root / "counts.csv"
        write(self.m, INDEX, self.records[::-1])
        write(self.p, history.FEATURES, TAGS)

    def test_story(self):
        url = history.read_manifest(A / "manifest.csv")[0]["page_url"]
        stats = {"identity": "test"}
        data = history.for_story([dict(item_url=url)], A, stats)
        self.assertEqual((len(data["counts"]), stats["captures"]), (136, 17))
        self.assertNotEqual(stats["identity"], "test")
        with self.assertRaises(ValueError):
            history.for_story([dict(item_url=url), dict(item_url="https://example.org/")], A, {})
        news = A.parent / "news"
        dest = self.root / "trace"
        main(
            [
                "trace",
                str(news / "follow.json"),
                str(news / "items.csv"),
                str(news / "values.csv"),
                "--events",
                str(news / "events.csv"),
                "--history",
                str(A),
                "--out",
                str(dest),
            ]
        )
        self.assertIn("2024-12-20T02:30:52Z", (dest / "trace.html").read_text())

    def test_boundaries(self):
        result = history.analyse(self.m, self.p, html=self.root)
        self.assertEqual([r["count"] for r in result["counts"]], list("1111002101"))
        self.assertEqual(
            [r["transition"] for r in result["transitions"]],
            ["disappeared", "count_changed", "unchanged", "disappeared", "appeared"],
        )
        dest = self.root / "one"
        main(["history", str(self.m), str(self.p), "--html", str(self.root), "--out", str(dest)])
        main(
            [
                "history",
                str(self.m),
                str(self.p),
                "--observed",
                str(dest / "counts.csv"),
                "--out",
                str(self.root / "two"),
            ]
        )
        for f in dest.iterdir():
            self.assertEqual(f.read_bytes(), (self.root / "two" / f.name).read_bytes())

    def test_archive(self):
        s = history.analyse(A / "manifest.csv", A / "probes.csv", observed=A / "counts.csv")
        self.assertEqual(
            (len(s["captures"]), len(s["counts"]), len(s["transitions"])), (17, 136, 128)
        )
        self.assertEqual(
            {
                (t["earlier"], t["later"])
                for t in s["transitions"]
                if t["transition"] != "unchanged"
            },
            {("H05", "H06")},
        )

    def test_manifest_sanity(self):
        for col, v in [
            (0, "C1"),
            (0, "/path"),
            (1, "2024-02-01T00:00:00Z"),
            (1, "2024-2-02T00:00:00Z"),
            (2, S + "x"),
            (3, "file:///local"),
            (4, "../x"),
            (5, "9"),
        ]:
            row = self.records[1].copy()
            row[col] = v
            write(self.m, INDEX, [self.records[0], row])
            with self.assertRaises(ValueError):
                history.read_manifest(self.m)
        write(self.m, INDEX, self.records[:1])
        with self.assertRaises(ValueError):
            history.read_manifest(self.m)

    def test_probes(self):
        for rows in [
            [],
            TAGS + TAGS,
            [("/p", "number", "x", "5")],
            [("n", "number", "x", "3,48")],
            [("n", "href", "x", "file:/abc")],
            [("n", "other", "x", "s")],
        ]:
            write(self.p, history.FEATURES, rows)
            with self.assertRaises(ValueError):
                history.read_probes(self.p)

    def test_partial_or_different_counts(self):
        with self.assertRaises(ValueError):
            history.analyse(self.m, self.p)
        good = history.analyse(self.m, self.p, html=self.root)
        base = [list(r.values()) for r in good["counts"]]
        for rows in [
            base[:3],
            base + [base[1]],
            base + [["other", "s", "p", "1"]],
            [[*base[0][:3], "-1"]] + base[1:],
            [["C1", "wrong", "p", "1"]] + base[1:],
        ]:
            write(self.data, history.COUNTS, rows)
            with self.assertRaises(ValueError):
                history.analyse(self.m, self.p, observed=self.data)

    def test_source_problems(self):
        with self.assertRaises(ValueError):
            history.analyse(self.m, self.p, html=self.root, observed=self.data)
        raw = b"<h1>Do not call a blank page a negative</h1>"
        with self.assertRaises(ValueError):
            history.extract(
                raw, dict(page_url=S, capture_id="x", sha256=sha256(raw).hexdigest()), []
            )
        (self.root / "copy1.html").write_bytes(raw)
        with self.assertRaises(ValueError):
            history.analyse(self.m, self.p, html=self.root)
        with patch.object(history, "read_manifest", return_value=[dict(file="../none")]):
            with self.assertRaises(ValueError):
                history.analyse(self.m, self.p, html=self.root)
