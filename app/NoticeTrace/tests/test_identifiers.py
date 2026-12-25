"""Relation-level identifiers are supporting evidence, not replacements."""

import json
import unittest
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from noticetrace import identifiers as ids
from noticetrace import jats, trace
from noticetrace.__main__ import main

EX = Path(__file__).resolve().parents[1] / "examples"
N = EX / "news"
A = "10.1111/alpha"
B = "10.1111/beta"


class CrossChecks(unittest.TestCase):
    def test_states(self):
        for a, b, c, d, want in [
            (A, "", "", set(), "link_only"),
            (A, "", "", {A}, "same_doi"),
            (A, "", "", {A, B}, "different_doi"),
            ("", "12", "", {B}, "unresolved_pmid"),
            ("", "12", A, set(), "mapped_only"),
            ("", "12", A, {A}, "same_pmid"),
            ("", "12", A, {B}, "different_pmid"),
            ("", "", "", {B}, "embedded_only"),
            ("", "", "", set(), "unavailable"),
        ]:
            self.assertEqual(ids.classify(a, b, c, d), want)

    def test_real(self):
        root = EX / "challenge"
        records, prior = jats.extract_directory(root / "xml")
        data = json.loads((EX / "identifiers/follow.json").read_text(encoding="utf8"))
        rows = ids.evidence(root / "xml", records, data)
        self.assertEqual(
            Counter(r["identifier_state"] for r in rows),
            {"same_doi": 143, "different_doi": 1, "same_pmid": 1},
        )
        r = next(r for r in rows if r["file"] == "D057.xml")
        self.assertEqual((r["link_routes"], r["object_routes"]), ("Crossref+MED", "no_candidate"))
        t = next(r for r in rows if r["file"] == "D069.xml")
        self.assertEqual(t["pmid"], "23565104")
        self.assertEqual(t["mapped_doi"], t["object_dois"])
        self.assertEqual(jats.extract_directory(root / "xml")[1], prior)
        w = next(r for r in ids.evidence(root / "xml", records) if r["file"] == "D069.xml")
        self.assertEqual((w["mapped_doi"], w["identifier_state"]), ("", "unresolved_pmid"))
        with TemporaryDirectory() as tmp:
            dest = Path(tmp) / "out"
            main(
                [
                    "jats",
                    str(root / "xml"),
                    "--targets",
                    str(root / "buttons.csv"),
                    "--snapshot",
                    str(EX / "identifiers/follow.json"),
                    "--out",
                    str(dest),
                ]
            )
            self.assertIn(
                "different_doi", (dest / "relation_ids.csv").read_text(encoding="utf-8-sig")
            )
            self.assertIn("23565104", (dest / "target_checks.html").read_text(encoding="utf-8"))

    def test_scoped(self):
        with TemporaryDirectory() as tmp:
            d = Path(tmp)
            (
                d / "r.xml"
            ).write_text("""<article article-type="correction" xmlns:xlink="http://www.w3.org/1999/xlink">
              <front><article-meta><article-id pub-id-type="doi">10.5555/n</article-id>
              <related-article related-article-type="corrected-article" xlink:href="10.5555/n"/>
              <related-article related-article-type="corrected-article" xlink:href="23565104"><object-id>10.7777/only</object-id></related-article>
              <related-article related-article-type="corrected-article" xlink:href="10.3333/abc"><object-id>10.3333/Abc</object-id></related-article>
              <related-article related-article-type="reviewed-article"><object-id>10.9999/irrelevant</object-id></related-article>
              </article-meta></front><back><object-id>10.1111/ref</object-id></back></article>""")
            rows = ids.evidence(d, jats.extract_directory(d)[0])
            self.assertEqual(
                [v["identifier_state"] for v in rows], ["unavailable", "embedded_only", "same_doi"]
            )
            self.assertEqual(rows[1]["pmid"], "")
            self.assertEqual(rows[2]["link_routes"], "not_queried")

    def test_story_context(self):
        rows = trace.compare_values(
            json.loads((N / "follow.json").read_text()),
            N / "context_items.csv",
            N / "events.csv",
            N / "values.csv",
        )
        self.assertEqual(len(rows), 14)
        self.assertEqual(
            [r["item_id"] for r in rows if r["companion_count"] == "1"],
            ["L01", "L03", "T01", "T02", "T03", "T04"],
        )
        self.assertEqual([r["item_id"] for r in rows if r["companion_count"] == "0"], ["L02"])
        self.assertEqual(sum(r["companion_count"] == "" for r in rows), 7)

    def test_no_context_inference(self):
        x = dict(
            article_doi=A,
            outlet="Journal",
            item_url="https://example.org/news",
            published="2024-01-20",
            edition="2024-03-12",
            notice_doi=B,
            quantity="one",
            unit="g",
            match="prior",
        )
        y = dict(x, match="revised")
        r = [x, y, dict(y)]
        trace.companion_counts(r)
        self.assertEqual([a["companion_count"] for a in r], ["2", "1", "1"])
        for k in [
            "quantity",
            "notice_doi",
            "item_url",
            "edition",
            "outlet",
            "article_doi",
            "unit",
            "published",
        ]:
            rows = [dict(x), dict(y, **{k: "else"})]
            trace.companion_counts(rows)
            self.assertEqual([r["companion_count"] for r in rows], ["0", "0"])
        unknown = [dict(i, edition="") for i in [x, y]]
        trace.companion_counts(unknown)
        self.assertEqual([v["companion_count"] for v in unknown], ["", ""])
        u = [dict(i, item_url="") for i in [x, y]]
        trace.companion_counts(u)
        self.assertEqual([v["companion_count"] for v in u], ["", ""])
