"""Offline report tests using synthetic identifiers and deliberately awkward metadata."""

import unittest
from html.parser import HTMLParser

from noticetrace.report import render


class Elements(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.tags = []
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def find(self, tag):
        return [attrs for t, attrs in self.tags if t == tag]


def pair(**changes):
    return dict(
        {
            "journal": "Demo Research",
            "date": "2024-02-01",
            "article_pmid": "123",
            "notice_pmid": "456",
            "article_doi": "10.9999/abc",
            "notice_doi": "10.9999/xyz",
            "cr_article": "match",
            "cr_notice": "other_target",
            "epmc_article": "absent",
            "epmc_notice": "match",
            "pair_class": "article_only",
            "cr_article_targets": "10.9999/xyz",
            "cr_notice_targets": "10.9999/other",
            "cr_article_types": "correction",
            "cr_notice_types": "erratum",
        },
        **changes,
    )


class ReportTests(unittest.TestCase):
    def test_render_generator_and_display_both_ends(self):
        html = render(
            iter([pair(), pair(pair_class="both", cr_notice="match")]),
            {"n_notices": 2, "query": "A & B"},
        )
        doc = Elements(html)
        records = [r for r in doc.find("details") if r.get("class") == "pair"]
        self.assertEqual([r["data-group"] for r in records], ["article_only", "both"])
        self.assertEqual(records[0]["data-states"], "absent match match other_target")
        self.assertIn("10.9999/other", records[0]["data-find"])
        self.assertEqual(records[0]["data-article-doi"], "10.9999/abc")
        self.assertEqual(records[0]["data-notice-doi"], "10.9999/xyz")
        self.assertEqual(records[0]["data-article-pmid"], "123")
        self.assertEqual(records[0]["data-notice-pmid"], "456")
        self.assertIn("仅匹配公告标识符", html)
        self.assertIn("A &amp; B", html)
        self.assertIn("学术出版更正链接核查", html)
        self.assertIn("updated-by", html)
        self.assertIn("update-to", html)
        self.assertIn("https://europepmc.org/article/MED/123", html)
        self.assertIn("https://api.crossref.org/works/10.9999/xyz", html)
        self.assertEqual(len(doc.find("a")), 13)
        self.assertFalse(any("src" in d for _, d in doc.tags))

    def test_no_rows(self):
        html = render([], {"n_notices": 0})
        self.assertIn("0 notices", html)
        self.assertIn('<p id="empty">', html)
        self.assertNotIn('class="pair"', html)

    def test_imported_pair_attribution_and_unresolved_pmid(self):
        html = render(
            [
                pair(
                    journal="",
                    date="",
                    article_pmid="",
                    notice_pmid="",
                    epmc_article="unresolved",
                    epmc_notice="unresolved",
                )
            ],
            {"mode": "pairs", "n_notices": 1, "query": "Demo & Partners"},
        )
        self.assertIn("Demo &amp; Partners", html)
        self.assertIn("1 distinct notice DOI", html)
        self.assertNotIn("Europe PMC query", html)
        self.assertNotIn("Each pair starts", html)
        self.assertIn("DOI 10.9999/abc / 10.9999/xyz", html)
        self.assertNotIn("https://europepmc.org/", html)

    def test_metadata_cannot_add_markup_or_control_link_host(self):
        payload = '"><img src=x onerror="alert(1)"></script><script>'
        row = {k: payload for k in pair()}
        row.update(note=payload, notice_doi="javascript:alert(1)", article_doi="10.9999/a?x=#a&b")
        html = render([row], {k: payload for k in ("n_notices", "retrieved_utc", "query")})
        doc = Elements(html)
        self.assertFalse(doc.find("img"))
        self.assertEqual(len(doc.find("script")), 1)
        self.assertNotIn(payload, html)
        links = doc.find("a")
        self.assertEqual(
            [a["href"] for a in links],
            [
                "https://api.crossref.org/works/10.9999/a%3Fx%3D%23a%26b",
                "https://doi.org/10.9999/a%3Fx%3D%23a%26b",
                "https://www.ncbi.nlm.nih.gov/home/about/policies/",
            ],
        )
        self.assertTrue(all(a["rel"] == "noopener noreferrer" for a in links))
        self.assertFalse(any(k.startswith("on") for _, d in doc.tags for k in d))

    def test_no_link_for_dot_segments_or_unresolved_identifier(self):
        doc = Elements(
            render(
                [
                    pair(
                        article_doi="10.9999/../",
                        notice_doi="",
                        article_pmid=None,
                        notice_pmid="bad",
                    )
                ],
                {},
            )
        )
        self.assertEqual(
            [a["href"] for a in doc.find("a")],
            ["https://www.ncbi.nlm.nih.gov/home/about/policies/"],
        )
