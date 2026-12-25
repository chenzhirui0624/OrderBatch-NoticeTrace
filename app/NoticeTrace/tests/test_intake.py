"""Offline tests for the news-first adapter."""

import contextlib
import csv
import io
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from noticetrace.__main__ import main
from noticetrace.desk import sources
from noticetrace.intake import COLUMNS, intake, project, records

URL = "https://example.org/123"
DAY = "2025-06-23"
SAMPLE = (
    '<meta property="og:url" content="'
    + URL
    + '"><meta property="article:published_time" content="'
    + DAY
    + 'T11:22:33Z">'
    '<a href="https://doi.org/10.1111/outside"></a><article><a href="https://doi.org/10.1111/aside"></a>'
    '<div class="main article"><div><a href="https://doi.org/10.1111/a">paper</a></div><div><a href="/paper">journal</a>'
    '<a href="https://dx.doi.org/10.1111/b#top"></a><a href="http://doi.org/10.1111/A"></a></div></div></article>'
    "<article-link>10.1111/aside</article-link>"
)
BASE = ["A", "a.html", "Paper", DAY, URL]


class Adapter(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        self.csv = self.folder / "manifest.csv"
        self.populate(BASE)
        (self.folder / "a.html").write_text(SAMPLE, encoding="utf-8")

    def populate(self, *rows):
        with self.csv.open("w", encoding="utf8", newline="") as f:
            x = csv.writer(f)
            x.writerow(COLUMNS)
            x.writerows(rows)

    def sample(self):
        return project(self.csv, self.folder, "main", True)

    def test_scope(self):
        d = self.sample()
        self.assertEqual(d["pages"][0]["links"], ["10.1111/a", "10.1111/b", "10.1111/a"])
        self.assertEqual(len(project(self.csv, self.folder)["pages"][0]["links"]), 4)
        files, items, links, meta = intake(d)
        self.assertEqual((files[0]["status"], len(items), len(links)), ("included", 2, 3))
        self.assertEqual(items[0]["locator"], "DOI link positions in article: 1, 3")
        self.assertEqual(links[-1]["position"], "2")
        self.assertEqual(meta, dict(pages=1, statuses={"included": 1}, links=3, items=2, dois=2))

    def test_absence(self):
        self.populate(
            BASE,
            ["B", "b.html", "Example", DAY, URL + "/b"],
            ["C", "absent.html", "Example", DAY, URL + "/c"],
        )
        (self.folder / "b.html").write_bytes(b"\xff")
        d = self.sample()
        self.assertEqual(
            intake(d)[-1]["statuses"], {"included": 1, "invalid_utf8": 1, "unavailable": 1}
        )
        (self.folder / "a.html").write_text(SAMPLE.replace(URL, URL + "/extra"))
        self.assertEqual(intake(self.sample())[0][0]["status"], "identity_mismatch")
        (self.folder / "a.html").write_text(SAMPLE + SAMPLE)
        self.assertEqual(intake(self.sample())[0][0]["status"], "ambiguous_scope")
        (self.folder / "a.html").write_text("<article><p>10.1234/test</p></article>")
        self.assertEqual(intake(self.sample())[0][0]["status"], "ambiguous_scope")
        self.assertEqual(intake(project(self.csv, self.folder))[0][0]["status"], "included")

    def test_input(self):
        for rows in [
            [],
            [BASE, BASE],
            [["x?", *BASE[1:]]],
            [[BASE[0], "../a", *BASE[2:]]],
            [["x", "..", *BASE[2:]]],
        ]:
            self.populate(*rows)
            with self.assertRaises(ValueError):
                records(self.csv)
        with self.assertRaises(ValueError):
            project(self.csv, self.folder, "more words")

    def test_modified(self):
        d = self.sample()
        r = d["pages"][0]
        for v in [None, dict(), dict(d, pages=[]), dict(d, pages=[None]), dict(d, pages=[r, r])]:
            with self.assertRaises(ValueError):
                intake(v)
        for key, value in [
            ("links", None),
            ("links", ["10.1111/A"]),
            ("links", [4]),
            ("sha256", "bad"),
            ("outlet", ""),
            ("status", "oops"),
        ]:
            with self.assertRaises(ValueError):
                intake(dict(d, pages=[dict(r, **{key: value})]))

    def test_integration(self):
        first = self.folder / "first"
        second = self.folder / "again"
        main(
            [
                "intake",
                str(self.csv),
                "--html",
                str(self.folder),
                "--region",
                "main",
                "--identity",
                "--out",
                str(first),
            ]
        )
        start = first / "observations.json"
        self.assertEqual(json.loads(start.read_text()), self.sample())
        main(["intake", str(start), "--out", str(second)])
        self.assertEqual((first / "origins.txt").read_text(), "10.1111/a\n10.1111/b\n")
        self.assertEqual(len(sources(first / "items.csv")), 2)
        for f in first.iterdir():
            self.assertEqual((second / f.name).read_bytes(), f.read_bytes())
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            main(["intake", str(start), "--region", "main", "--out", str(second)])
