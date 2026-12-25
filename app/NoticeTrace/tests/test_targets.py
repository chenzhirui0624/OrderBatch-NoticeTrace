"""The fixture uses a withheld set of observations. Never guess a missing target."""

import csv
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from noticetrace.__main__ import main
from noticetrace.targets import compare_targets, state

N = "10.9999/notice"
Q = "10.9999/other"
A = "10.9999/a"
B = "10.9999/b"
U = "https://example.org/source"
GENRE = dict(file="a.xml", flag="other_genre", document_doi=N)
PAIRS = [dict(notice_doi=N, article_doi=k) for k in (A, B)]


class TestTargets(unittest.TestCase):
    def test_states(self):
        for xml, observed, expected in [
            ([], [], "unobserved"),
            ([A], [], "unobserved"),
            ([], [B], "observed_only"),
            ([A, B], [B, A], "same"),
            ([A], [B], "disjoint"),
            ([A, B], [B], "partial"),
            ([B], [A, B], "partial"),
        ]:
            self.assertEqual(state(set(xml), set(observed)), expected)

    def test_bad_rows(self):
        with TemporaryDirectory() as work:
            p = Path(work) / "obs.csv"
            for observations in [
                [(N, N, U)],
                [(Q, A, U)],
                [(N, B, U), (N, B.upper(), U)],
                [(N, A, "file:///a")],
            ]:
                with p.open("w", newline="") as f:
                    csv.writer(f).writerows(
                        [("notice_doi", "article_doi", "source_url"), *observations]
                    )
                with self.assertRaises(ValueError):
                    compare_targets([GENRE], PAIRS, p)
            with self.assertRaises(ValueError):
                compare_targets([GENRE, GENRE], PAIRS, p)

    def test_sources_kept(self):
        with TemporaryDirectory() as work:
            p = Path(work) / "obs.csv"
            p.write_text("notice_doi,article_doi,source_url\n" + f"{N},{A},{U}\n{N},{Q},{U}/2\n")
            first, second = compare_targets(
                [GENRE, dict(GENRE, file="b.xml", document_doi="")], PAIRS, p
            )
            self.assertEqual(
                first,
                dict(
                    GENRE,
                    shared=A,
                    only_xml=B,
                    only_observed=Q,
                    target_state="partial",
                    via_notice="",
                    source_urls=U + " | " + U + "/2",
                    xml_count="2",
                    observed_count="2",
                ),
            )
            self.assertEqual(second["target_state"], "unobserved")

    def test_two_hops(self):
        with TemporaryDirectory() as work:
            p = Path(work) / "obs.csv"
            p.write_text("notice_doi,article_doi,source_url\n" + f"{N},{Q},{U}\n")
            groups = [GENRE, dict(GENRE, document_doi=Q, file="q.xml")]
            pairs = PAIRS + [dict(notice_doi=Q, article_doi=B)]
            first, second = compare_targets(groups, pairs, p)
            self.assertEqual(first["target_state"], "disjoint")
            self.assertEqual(first["via_notice"], Q + " -> " + B)
            self.assertEqual(first["only_observed"], Q)
            self.assertEqual(second["target_state"], "unobserved")

    def test_command(self):
        with TemporaryDirectory() as work:
            d = Path(work)
            xml = f'<article article-type="correction" xmlns:xlink="http://www.w3.org/1999/xlink"><front><article-meta><article-id pub-id-type="doi">{N}</article-id><title-group><article-title>Corrigendum</article-title></title-group><related-article related-article-type="corrected-article" xlink:href="{B}"/></article-meta></front></article>'
            (d / "a.xml").write_text(xml)
            p = d / "obs.csv"
            p.write_text("notice_doi,article_doi,source_url\n" + f"{N},{A},{U}\n")
            main(["jats", str(d), "--targets", str(p), "--out", str(d / "results")])

            def row(name):
                with (d / "results" / name).open(encoding="utf-8-sig", newline="") as f:
                    return next(csv.DictReader(f))

            self.assertEqual(row("target_checks.csv")["target_state"], "disjoint")
            self.assertEqual(row("publisher_pairs.csv")["article_doi"], B)
            self.assertEqual(row("genre_checks.csv")["flag"], "no_rule_trigger")
