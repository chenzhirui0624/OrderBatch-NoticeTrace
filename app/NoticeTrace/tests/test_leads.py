"""Adversarial title comparisons use invented records only."""

import contextlib
import csv
import io
import json
import tempfile
import unittest
from pathlib import Path

from noticetrace.__main__ import main
from noticetrace.leads import normalize, screen
from noticetrace.leads_report import render

TITLE = "The Value of a Local Newspaper"
ORIGINAL = ["J", "10.1234/source", 2021, TITLE, ""]
NOTICE = ["J", "10.1234/notice", 2023, "Correction to: " + TITLE, ""]


class LeadTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.csv = self.root / "titles.csv"

    def run_case(self, *records):
        with self.csv.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(["journal", "doi", "year", "title", "subtitle"])
            w.writerows(records)
        return screen(self.csv)

    def test_clean(self):
        self.assertEqual(normalize("ＰRINT: <i>News</i> &amp; 信息—A_B"), "print news 信息 a b")

    def test_unique(self):
        rows, stats = self.run_case(ORIGINAL, NOTICE)
        self.assertEqual(rows[0]["possible_article_doi"], ORIGINAL[1])
        self.assertEqual(stats["leads"], 1)
        self.assertEqual(stats["abstentions"], 0)

    def test_subtitle(self):
        row = [*ORIGINAL[:3], "The value", "of a local newspaper"]
        n = [*NOTICE[:2], 2021, "ERRATUM: THE value of A LOCAL newspaper!", ""]
        self.assertEqual(self.run_case(row, n)[0][0]["status"], "lead")

    def test_prohibit_short_and_label_only(self):
        for t, status in [("Erratum", "generic"), ("Corrigendum for: A local newspaper", "short")]:
            row = [*NOTICE[:3], t, ""]
            result = self.run_case(row)[0][0]
            self.assertEqual(result["status"], status)
            self.assertFalse(result["possible_article_doi"])

    def test_journal(self):
        row = ["Another", *ORIGINAL[1:]]
        self.assertEqual(self.run_case(row, NOTICE)[0][0]["status"], "absent")

    def test_chronology(self):
        row = [*ORIGINAL[:2], 2024, *ORIGINAL[3:]]
        self.assertEqual(self.run_case(row, NOTICE)[0][0]["status"], "later")

    def test_tie(self):
        row = ["J", "10.1234/alternative", *ORIGINAL[2:]]
        results, total = self.run_case(row, ORIGINAL, NOTICE)
        self.assertEqual(results[0]["status"], "collision")
        self.assertEqual(results[0]["match_count"], "2")
        self.assertEqual(total["repeated_original_titles"], 1)

    def test_repeated_notice(self):
        extra = ["J", "10.1234/second", *NOTICE[2:]]
        results, total = self.run_case(extra, NOTICE, ORIGINAL)
        self.assertEqual(total["leads"], 2)
        self.assertEqual(len(results), 2)

    def test_absent_and_duplicate(self):
        row = [*ORIGINAL[:3], "", ""]
        self.assertEqual(self.run_case(row)[1]["missing_titles"], 1)
        with self.assertRaises(ValueError):
            self.run_case(ORIGINAL, ["J", "https://doi.org/10.1234/Source", *ORIGINAL[2:]])

    def test_invalid_catalogue(self):
        for entry in [
            ["", *ORIGINAL[1:]],
            ["J", "x", *ORIGINAL[2:]],
            [*ORIGINAL[:2], 20, *ORIGINAL[3:]],
            ORIGINAL[:-1],
            [*ORIGINAL, "too much"],
        ]:
            with self.assertRaises(ValueError):
                self.run_case(entry)
        with self.assertRaises(ValueError):
            self.run_case()
        self.csv.write_text("journal,year,title,title,doi\n")
        with self.assertRaises(ValueError):
            screen(self.csv)

    def test_markup_in_published_titles(self):
        from noticetrace.leads_report import title_text

        self.assertEqual(
            title_text("<i>Books</i> &amp; &lt;strong&gt;news&lt;/strong&gt;"), "Books &amp; news"
        )
        self.assertEqual(title_text("x &lt; y"), "x &lt; y")
        self.assertIn("&lt;script&gt;", title_text("&lt;script&gt;"))
        self.assertIn("&lt;i class=", title_text('<i class="foreign">'))

    def test_escape(self):
        r, s = self.run_case(
            ["<img src=x>", *NOTICE[1:3], "Correction: <script>alert(1)</script>", ""]
        )
        page = render(r, s)
        self.assertIn("&lt;img", page)
        self.assertNotIn("<script>alert", page)
        self.assertIn("未提出配对", page)

    def test_cli_keeps_hints_out_of_pair_schema(self):
        self.run_case(ORIGINAL, NOTICE)
        d = self.root / "report"
        with contextlib.redirect_stdout(io.StringIO()):
            main(["leads", str(self.csv), "--out", str(d)])
        self.assertEqual(json.loads((d / "summary.json").read_text())["leads"], 1)
        self.assertIn("10.1234/source", (d / "leads.html").read_text())
        with (d / "title_review.csv").open(encoding="utf-8-sig", newline="") as f:
            row = next(csv.DictReader(f))
        self.assertNotIn("article_doi", row)
        self.assertEqual(row["possible_article_doi"], ORIGINAL[1])

    def inspection(self, **kwargs):
        dest = self.root / "inspection.csv"
        raw = dict(
            case_id="X01",
            article_doi=ORIGINAL[1],
            notice_doi=NOTICE[1],
            source_url="https://example.org/notice",
            method="<inspect>",
            assessment="uncertain",
            checked_utc="2026-12-22",
        )
        with dest.open("w", newline="") as stream:
            w = csv.DictWriter(stream, fieldnames=raw)
            w.writeheader()
            w.writerow({**raw, **kwargs})
        return dest

    def test_separate_inspection(self):
        from noticetrace.leads import annotate

        rows, stats = self.run_case(ORIGINAL, NOTICE)
        checked = annotate(rows, self.inspection())
        self.assertEqual(checked[0]["assessment"], "uncertain")
        self.assertEqual(checked[0]["status"], "lead")
        self.assertNotIn("assessment", rows[0])
        page = render(checked, stats)
        self.assertIn("&lt;inspect&gt;", page)
        self.assertIn("https://example.org/notice", page)

    def test_inspection_errors(self):
        from noticetrace.leads import annotate

        rows, _ = self.run_case(ORIGINAL, NOTICE)
        for kwargs in (
            dict(source_url="javascript:alert(1)"),
            dict(article_doi="10.1234/different"),
            dict(assessment="exact"),
        ):
            with self.assertRaises(ValueError):
                annotate(rows, self.inspection(**kwargs))

    def test_snapshot_requirement(self):
        from noticetrace.leads import annotate

        snapshot = json.loads(
            (Path(__file__).resolve().parents[1] / "examples/editorial/follow.json").read_text(
                encoding="utf-8"
            )
        )
        rows, stats = self.run_case(ORIGINAL, NOTICE)
        with self.assertRaises(ValueError):
            annotate(rows, snapshot=snapshot)
        a = snapshot["discovery"][0]["article_doi"]
        n = snapshot["discovery"][0]["notice_doi"]
        rows, stats = self.run_case(
            ["J", a, *ORIGINAL[2:]],
            ["J", n, *NOTICE[2:]],
            NOTICE,
            ["J", "10.1234/other", 2026, "Correction", ""],
        )
        checked = annotate(rows, snapshot=snapshot)
        self.assertEqual(
            {r["discovery_check"] for r in checked},
            {"", "+".join(snapshot["discovery"][0]["via"]), "not_returned"},
        )
        self.assertIn("Not returned", render(checked, stats))
