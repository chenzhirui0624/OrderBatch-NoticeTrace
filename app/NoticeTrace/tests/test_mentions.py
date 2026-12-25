"""Coded news mentions are supplied by researchers. No link is inferred."""

import contextlib
import csv
import io
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from noticetrace.__main__ import main
from noticetrace.desk import sources
from noticetrace.intake import SCHEMA, Article, path_hint
from noticetrace.mention_report import render
from noticetrace.mentions import REQUIRED, coverage

URL = "https://example.org/news"
A = "10.1111/one"
B = "10.1111/two"
REAL = "10.1016/j.chemosphere.2024.143319"
SAMPLE = Path(__file__).resolve().parents[1] / "examples" / "news" / "follow.json"
ONE = ["a", URL, A, "1", "1"]


def projected(url=URL, key="P", status="parsed", links=None, hints=None):
    return dict(
        page_id=key,
        item_url=url,
        outlet="Example",
        published="2021-06-10",
        file=key + ".html",
        sha256="a" * 64,
        status=status,
        articles=1,
        regions=0,
        dates=[],
        urls=[],
        links=links or [],
        path_hints=[] if hints is None else hints,
    )


def pages(*records):
    return dict(schema=SCHEMA, scope="", identity=False, pages=list(records))


class TestCoded(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root / "source.csv"

    def file(self, *lines, fields=REQUIRED):
        with self.path.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(fields)
            writer.writerows(lines)
        return self.path

    def test_input_integrity(self):
        for value in [
            (),
            (ONE, ONE),
            (["?a", *ONE[1:]],),
            (ONE[:-1],),
            ([*ONE, "x"],),
            (["a", URL, A, "0", ""],),
            (["a", URL, "", "0", "1"],),
            (["a", URL, A, "?", "1"],),
            (["a", URL, A, "1", "2"],),
            (["a", URL, "", "0", ""], ["c", URL, "", "0", ""]),
            (["a", URL, "", "0", ""], ["c", *ONE[1:]]),
            (["a", "not a link", A, "1", "1"],),
        ]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                coverage(self.file(*value))
        for fields in (REQUIRED[:-1], (*REQUIRED, "linked")):
            with self.assertRaises(ValueError):
                coverage(self.file(ONE, fields=fields))

    def test_all_rows_are_preserved(self):
        rows, items, extras, targets, stats = coverage(
            self.file(
                ONE,
                ["b", URL, "https://doi.org/10.1111/OnE", "1", ""],
                ["c", URL + "/b", "pmid:10", "1", "0"],
                ["d", URL + "/c", "", "1", ""],
                ["e", URL + "/d", "", "0", ""],
            )
        )
        self.assertEqual(
            [x["eligibility"] for x in rows],
            ["doi", "doi", "unsupported", "no_identifier", "no_mention"],
        )
        self.assertEqual([x["article_doi"] for x in items], [A, A])
        self.assertEqual(stats["all"]["pages"], 4)
        self.assertEqual(stats["all"]["page_article_pairs"], 1)
        self.assertEqual(stats["by_link"]["unknown"]["rows"], 2)
        self.assertIsNone(stats["by_link"]["absent"]["with_candidates"])
        self.assertEqual(extras + targets, [])
        self.assertEqual(rows[0]["resolver"], "unobserved")
        self.assertEqual(rows[0]["candidates"], "")

    def test_scope_and_extra_pairs(self):
        sample = self.file(ONE, ["b", URL, B, "1", "0"], ["c", URL + "/c", A, "1", "1"])
        docs = pages(
            projected(links=[A, A, A + "/"]),
            projected(URL + "/c", "C", "unavailable"),
            projected(URL + "/x", "X", links=[A]),
        )
        rows, _, extra, _, stats = coverage(sample, docs)
        self.assertEqual([x["resolver"] for x in rows], ["observed", "not_seen", "unobserved"])
        self.assertEqual(rows[0]["path_review"], "resolver_slash")
        self.assertEqual(rows[2]["page_state"], "unavailable")
        self.assertEqual([u["scope"] for u in extra], ["coded_page", "other_page"])
        self.assertEqual(stats["observed_only_pairs"], 2)

    def test_path_anchors_never_create_new_dois(self):
        sample = self.file(ONE, ["b", URL, B, "1", "0"])
        docs = pages(
            projected(
                hints=[
                    ["medicine.org", A],
                    ["paper.org", B + "/"],
                    ["ver.net", A + "/v2"],
                    ["other.org", A + "2"],
                ]
            )
        )
        rows, items, extras, _, stats = coverage(sample, docs)
        self.assertEqual([x["path_review"] for x in rows], ["path_exact", "path_slash"])
        self.assertEqual([x["path_hosts"] for x in rows], ["medicine.org", "paper.org"])
        self.assertEqual([x["article_doi"] for x in items], [A, B])
        self.assertEqual(extras, [])
        self.assertEqual(stats["rows_with_path_hints"], 2)
        self.assertEqual(stats["all"]["resolver"], {"not_seen": 2})

    def test_do_not_strip_legal_suffix(self):
        rows, _, extras, _, _ = coverage(
            self.file(ONE, ["b", URL, A + "/", "1", "0"]), pages(projected(links=[A + "/"]))
        )
        self.assertEqual(rows[0]["path_review"], "ambiguous")
        self.assertEqual(rows[1]["path_review"], "")
        self.assertEqual(rows[1]["resolver"], "observed")
        self.assertEqual(rows[0]["resolver"], "not_seen")
        self.assertEqual(extras, [])

    def test_invalid_paths(self):
        for value in [
            "bad",
            ["x"],
            [["doi.org", A]],
            [["dx.doi.org", A]],
            [["local"]],
            [["local", 7]],
            [["bad@host", A]],
            [["ok", ""]],
            [["ok", "zero"]],
        ]:
            with self.subTest(val=value), self.assertRaises(ValueError):
                coverage(self.file(ONE), pages(projected(hints=value)))

    def test_anchor_scope_and_normalization(self):
        self.assertEqual(path_hint("https://Ex.com/p/10.1111%2FOnE?q=2#k"), ["ex.com", A])
        for url in [
            "https://doi.org/" + A,
            "https://[",
            "https://dx.doi.org/" + A,
            "//abc.org/" + A,
            "https://user@abc.org/" + A,
            "https://site.org/%ff",
            "https://site.org/noid",
            "https://site.org/10.1234/./file",
            "https:///10.1234/thing",
        ]:
            self.assertIsNone(path_hint(url))
        a = Article("body", True)
        a.feed(
            '<article><a href="https://site.org/'
            + A
            + '"></a><div class="body"><a href="https://doi.org/'
            + A
            + '"></a><a href="https://e.org/page/'
            + B
            + '"></a><a href="/other"></a></div></article>'
        )
        a.close()
        self.assertEqual(a.info["path_hints"], [["e.org", B]])
        self.assertEqual(a.info["links"], [A])

    def test_candidates_count_rows_and_notices_separately(self):
        f = self.file(["c", URL, REAL, "1", "0", "A B"], fields=(*REQUIRED, "locator"))
        rows, items, _, targets, stats = coverage(f, snapshot=json.loads(SAMPLE.read_text()))
        self.assertEqual(rows[0]["candidates"], "2")
        self.assertEqual(stats["by_link"]["absent"]["with_candidates"], 1)
        self.assertEqual(items[0]["locator"], "A B")
        self.assertEqual(len(targets), 2)
        self.assertIn("10.1016/j.chemosphere.2024.143903", render(rows, targets, stats))
        with self.assertRaisesRegex(ValueError, "never queried"):
            coverage(self.file(ONE), snapshot=json.loads(SAMPLE.read_text()))

    def test_queried_without_candidate(self):
        path = SAMPLE.parents[1] / "mentions"
        rows, _, _, targets, stats = coverage(
            self.file(["F001", URL, "10.1210/jendso/bvab048.851", "1", "1"]),
            snapshot=json.loads((path / "lookup.json").read_text()),
        )
        self.assertEqual(rows[0]["candidates"], "0")
        self.assertEqual(stats["all"]["with_candidates"], 0)
        self.assertIn('"notices":[]', render(rows, targets, stats))

    def test_empty_lookup_and_escaping(self):
        out = self.root / "no"
        f = self.file(["c", URL, "", "0", "", "</script>"], fields=(*REQUIRED, "outlet"))
        main(["mentions", str(f), "--out", str(out)])
        body = (out / "coverage.html").read_text()
        self.assertIn(r"\u003c/script>", body)
        self.assertFalse((out / "desk.html").exists())
        self.assertEqual((out / "origins.txt").read_bytes(), b"")
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            main(["mentions", str(f), "--out", str(out)])

    def test_cli_join(self):
        out = self.root / "output"
        f = self.file(["c", URL, REAL, "1", "0"])
        docs = self.root / "pages.json"
        docs.write_text(json.dumps(pages(projected(links=[REAL]))))
        main(
            ["mentions", str(f), "--pages", str(docs), "--snapshot", str(SAMPLE), "--out", str(out)]
        )
        self.assertEqual((out / "origins.txt").read_text(), REAL + "\n")
        self.assertEqual(sources(out / "items.csv")[0]["article_doi"], REAL)
        self.assertEqual(
            json.loads((out / "summary.json").read_text())["all"]["resolver"], {"observed": 1}
        )
        self.assertIn(REAL, (out / "desk.html").read_text())
        self.assertEqual(len(list(out.iterdir())), 7)
