"""Exact wording, overlapping strings, digest binding and the published example."""

import csv
import json
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from noticetrace import phrases as ph
from noticetrace.__main__ import main
from noticetrace.intake import COLUMNS, project
from noticetrace.phrase_view import render

EX = Path(__file__).resolve().parents[1] / "examples"


def load(f):
    return json.loads(f.read_text(encoding="utf-8"))


A = "10.1016/j.chemosphere.2024.143319"
N = "10.1016/j.chemosphere.2024.143903"
BASE = ["p", "x.html", "Outlet", "2024-12-30", "https://example.org/a"]
PROBE = ["case", "p-001", A, N, "OLD", "an old title"]
HTML = (
    '<article><p>OLD</p><div class="body"><script>old</script><p>AN<br>Old   <i>title</i>'
    f'<a href="https://doi.org/{A}"> #1</a></p><p>older <template><span>old</span></template>'
    "<p>Café</p>after</div></article>"
)


class Phrases(unittest.TestCase):
    def setUp(self):
        t = TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        self.pages = self.root / "pages.csv"
        self.probes = self.root / "tests.csv"
        self.source = self.root / "x.html"
        self.snap = load(EX / "news/follow.json")
        self.write(self.pages, COLUMNS, BASE)
        self.write(self.probes, ph.FIELDS, PROBE)
        self.source.write_text(HTML, encoding="utf-8")
        self.data = project(self.pages, self.root, "body")

    def write(self, f, *rows):
        with f.open("w", encoding="utf-8", newline="") as out:
            csv.writer(out).writerows(rows)

    def scan(self):
        return ph.check(self.data, self.snap, self.probes, folder=self.root)

    def test_exact(self):
        self.assertEqual(ph.fold("  Café   Straße"), "café strasse")
        self.assertEqual(ph.matches("123 4 423 123", "123"), [[0, 3], [10, 13]])
        other = ["two", *PROBE[1:4], "Café", "never"]
        self.write(self.probes, ph.FIELDS, PROBE, other)
        obs, rows, spans, meta = self.scan()
        self.assertEqual(meta, dict(probes=2, occurrences=3, status=dict(before=1, after=1)))
        self.assertEqual(rows[0]["nested"], "1")
        self.assertEqual(rows[0]["with_link"], "1")
        self.assertEqual(rows[1]["with_link"], "0")
        self.assertEqual(spans[-1]["paragraph"], "3")
        self.assertEqual(spans[0]["nested"], "yes")
        self.assertEqual(
            ph.check(self.data, self.snap, self.probes, observed=obs), (obs, rows, spans, meta)
        )
        self.assertNotIn("</script><img", render([{"bad": "</script><img"}], []))

    def test_additional(self):
        self.source.write_text(HTML.replace("older ", "Old "), encoding="utf-8")
        self.data = project(self.pages, self.root, "body")
        self.assertEqual(self.scan()[1][0]["result"], "both")
        for bad in [
            [],
            [PROBE, PROBE],
            [[*PROBE[:5], "old"]],
            [["?", *PROBE[1:]]],
            [[*PROBE[:3], A, *PROBE[4:]]],
        ]:
            self.write(self.probes, ph.FIELDS, *bad)
            with self.assertRaises(ValueError):
                self.scan()

    def test_local_files(self):
        row = self.data["pages"][0]
        for f in ["../x", "folder\\x", "missing"]:
            with self.assertRaises(ValueError):
                ph.read_blocks(self.root, "body", dict(row, file=f))
        with self.assertRaises(ValueError):
            ph.read_blocks(self.root, "body", dict(row, articles=2))
        self.source.write_text("new", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.scan()
        blank = project(self.pages, self.root, "body")
        with self.assertRaises(ValueError):
            ph.read_blocks(self.root, "body", blank["pages"][0])

    def test_observations(self):
        d, _, _, _ = self.scan()
        for o in [
            None,
            {},
            dict(d, identity="0"),
            dict(d, observations=[]),
            dict(d, observations=[{}]),
        ]:
            with self.assertRaises(ValueError):
                ph.check(self.data, self.snap, self.probes, observed=o)
        obs = d["observations"][0]
        x = obs["hits"][0]
        for bad in [
            None,
            {},
            dict(x, paragraph=0),
            dict(x, linked=1),
            dict(x, after=None),
            dict(x, before=[[0, 1]]),
            dict(x, before=[[0, 3]]),
            dict(x, before=[], after=[]),
            dict(x, before=[1]),
        ]:
            altered = deepcopy(d)
            altered["observations"][0]["hits"] = [bad]
            with self.assertRaises(ValueError):
                ph.check(self.data, self.snap, self.probes, observed=altered)

    def test_readout(self):
        folder = self.root / "out"
        base = EX / "digest"
        src = EX / "phrases"
        main(
            [
                "phrases",
                str(base / "observations.json"),
                str(base / "follow.json"),
                str(src / "probes.csv"),
                "--observed",
                str(src / "observed.json"),
                "--out",
                str(folder),
            ]
        )
        self.assertEqual(
            load(folder / "locations.json")["observations"],
            load(src / "browser.json")["observations"],
        )
        self.assertEqual(
            load(folder / "summary.json")["status"], dict(before=1, after=1, neither=8)
        )
