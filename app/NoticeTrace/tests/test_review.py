"""Synthetic publisher-page edge cases. No web requests."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from noticetrace.__main__ import main
from noticetrace.anchors import scan
from noticetrace.compare import other_updates
from noticetrace.review import join, render, summarize

A = "https://example.org/article"
N = "https://example.org/notice"
ID = "10.1234/notice"


def record():
    return dict(
        id="P01",
        article_doi="10.1234/article",
        notice_doi=ID,
        a_url=A,
        n_url=N,
        a_code="direct",
        n_code="indexed",
        a_evidence="Seen",
        n_evidence="Indexed",
        subject="Test",
        subject_url=N,
        checked_utc="2026-01-01T00:00:00Z",
        coder="fixture",
    )


def data():
    return dict(
        schema=1, meta={"mode": "pairs"}, med={}, pairs=[["10.1234/article", ID]], crossref={}
    )


class Review(unittest.TestCase):
    def test_anchor_identity(self):
        raw = b'<a href="/notice#title">1</a><a href="https://doi.org/10.1234%2FNotice">2</a>'
        self.assertEqual(
            [r["basis"] for r in scan(raw, A, ID, N)["hits"]], ["publisher_url", "doi_resolver"]
        )

    def test_anchor_decoys(self):
        raw = b"""<a href="https://example.org/notice2">1</a>
        <template><a href="/notice">2</a></template><div>10.1234/notice</div>
        <a href="https://doi.org.example.org/10.1234/notice">3</a>
        <a href="https://doi.org@other.org/10.1234/notice">4</a>
        <a href="https://example.org/notice?target=1">5</a>"""
        self.assertEqual(scan(raw, A, ID, N)["hits"], [])

    def test_reject_same_url(self):
        with self.assertRaises(ValueError):
            scan(b"", A, ID, A)

    def test_anchors_cli(self):
        with TemporaryDirectory() as tmp:
            f = Path(tmp) / "page.html"
            f.write_text('<a href="/notice">1</a>')
            out = Path(tmp) / "scan.json"
            main(
                [
                    "anchors",
                    str(f),
                    "--page-url",
                    A,
                    "--target-url",
                    N,
                    "--target-doi",
                    ID,
                    "--out",
                    str(out),
                ]
            )
            self.assertIn("publisher_url", out.read_text())

    def test_distinct_evidence(self):
        rows = join(data(), [record()])
        counts = summarize(rows)["all"]
        self.assertEqual((counts["anchor_both"], counts["direct_both"]), (1, 0))

    def test_reject_repeated_or_swapped(self):
        with self.assertRaises(ValueError):
            join(data(), [record(), record()])
        with self.assertRaises(ValueError):
            join(data(), [dict(record(), article_doi=ID, notice_doi="10.1234/article")])

    def test_reject_invalid_metadata(self):
        for args in [
            dict(a_url="javascript:alert(1)"),
            dict(a_code="no"),
            dict(checked_utc="2026-01-01"),
        ]:
            with self.assertRaises(ValueError):
                join(data(), [dict(record(), **args)])

    def test_escape_note(self):
        rows = join(data(), [dict(record(), subject="<script>alert(1)</script>")])
        self.assertNotIn("<script>alert(1)</script>", render(rows))

    def test_preserve_other_types(self):
        d = {
            "seeds": [{"article_doi": ID}],
            "crossref": {
                ID: {
                    "updated-by": [
                        {"DOI": ID, "type": "retraction"},
                        {"DOI": "10.1234/other", "type": "addendum"},
                    ]
                }
            },
        }
        self.assertEqual([r["update_type"] for r in other_updates(d)], ["retraction", "addendum"])
