"""Complete local articles and JATS fixtures. All test prose and DOIs are synthetic."""

import csv
import io
import json
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from noticetrace import documents as mod
from noticetrace.__main__ import main
from noticetrace.locate import rank

EX = Path(__file__).resolve().parents[1] / "examples/documents"
HEADER = "story_id,article_doi,title\n"
Q = "Q,10.5555/example,Travel\n"


def xml(body, refs):
    return f'<article xmlns:xlink="http://www.w3.org/1999/xlink"><body>{body}</body><back><ref-list>{refs}</ref-list></back></article>'.encode()


def ref(name="a", doi="10.5555/nt", title="Rain"):
    return f'<ref id="{name}"><article-title>{title}</article-title><pub-id pub-id-type="doi">{doi}</pub-id></ref>'


def bibr(ids):
    return f'<xref ref-type="bibr" rid="{ids}">[3–8]</xref>'


class DocumentTests(unittest.TestCase):
    def setUp(self):
        d = TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.tmp = Path(d.name)
        self.input = self.tmp / "q.csv"
        self.input.write_text(HEADER + Q, encoding="utf-8")
        self.story = self.tmp / "Q.html"
        self.source = self.tmp / "S.xml"

    def test_scoped_html(self):
        self.story.write_text(
            '<article><p>Header</p><div class="main two"><p> </p><p>Rain <b>ON</b><br>Sunday<script>fail</script></p></div></article>',
            encoding="utf-8-sig",
        )
        _, display, meta = mod.extract_articles(self.input, self.tmp, "two")
        self.assertEqual(display, {"Q": {"P0002": "Rain ON Sunday"}})
        self.assertEqual((meta[0]["paragraphs"], meta[0]["retained"]), (2, 1))
        self.assertEqual(len(mod.extract_articles(self.input, self.tmp)[1]["Q"]), 2)
        with self.assertRaisesRegex(ValueError, "one selected region"):
            mod.extract_articles(self.input, self.tmp, "missing")
        with self.assertRaisesRegex(ValueError, "single CSS"):
            mod.extract_articles(self.input, self.tmp, "main two")

    def test_rejected_directories(self):
        with self.assertRaisesRegex(ValueError, "regular local"):
            mod.extract_articles(self.input, self.tmp)
        with self.assertRaisesRegex(ValueError, "JATS .xml"):
            mod.extract_jats(self.tmp)
        self.input.write_text(HEADER + Q + Q.replace("Q,", "q,"), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "ignoring case"):
            mod.extract_articles(self.input, self.tmp)
        with (
            patch.object(Path, "glob", return_value=[Path("q.xml"), Path("Q.xml")]),
            self.assertRaisesRegex(ValueError, "ignoring case"),
        ):
            mod.extract_jats(self.tmp)
        with (
            patch.object(Path, "is_symlink", return_value=True),
            self.assertRaisesRegex(ValueError, "regular local"),
        ):
            mod._file(self.source)

    def test_unsafe_or_unsupported_inputs(self):
        self.story.write_text("<article><p>ok</p></article><article></article>")
        with self.assertRaisesRegex(ValueError, "one article"):
            mod.extract_articles(self.input, self.tmp)
        self.story.write_text("<article><p> </p></article>")
        with self.assertRaisesRegex(ValueError, "nonempty"):
            mod.extract_articles(self.input, self.tmp)
        self.story.write_bytes(b"\x80")
        with self.assertRaises(UnicodeDecodeError):
            mod.extract_articles(self.input, self.tmp)
        for data in [
            b"<!ENTITY",
            b"<",
            b"<article/>",
            b"<article><body/><body/></article>",
            b"\x00",
            b'<article xmlns="x"><body/></article>',
        ]:
            with self.assertRaises(ValueError):
                mod.read_jats(data)
        self.source.write_bytes(xml("<p>nothing</p>", "<ref/>"))
        with self.assertRaisesRegex(ValueError, "No explicit"):
            mod.extract_jats(self.tmp)

    def test_mixed_reference_fields(self):
        refs = ref() + ref("b", title="Sun") + ref("c", doi="10.5555/sample", title="")
        refs += '<ref><ext-link ext-link-type="doi">10.5555/abc</ext-link></ref>'
        refs += '<ref><ext-link xlink:href="https://doi.org/10.5555/def">Read</ext-link><object-id pub-id-type="doi">10.5555/other</object-id></ref>'
        refs += '<ref id="d"><article-title>Paper</article-title></ref>'
        _, queries, meta = mod.read_jats(xml("<p>Test</p>", refs))
        self.assertEqual(queries, {"10.5555/abc": "", "10.5555/nt": "", "10.5555/sample": ""})
        self.assertEqual(
            (
                meta["conflicting_dois"],
                meta["no_doi"],
                meta["missing_titles"],
                meta["conflicting_titles"],
            ),
            (1, 1, 2, 1),
        )

    def test_reference_locations_cannot_change_rank(self):
        locations = []
        for i in range(2):
            body = (
                "<sec>"
                + "".join(
                    "<p>" + v + (bibr("a") if i == j else "") + "</p>"
                    for j, v in enumerate(["Rain today", "Sun tomorrow"])
                )
                + "</sec>"
            )
            self.source.write_bytes(xml(body, ref()))
            features, _, sources = mod.extract_jats(self.tmp)
            positions, _ = mod.citation_map(self.tmp, sources)
            locations.append((rank(features), positions))
        self.assertEqual(locations[0][0], locations[1][0])
        self.assertNotEqual(locations[0][1], locations[1][1])
        self.source.write_bytes(xml("<p>Changed</p>", ref()))
        with self.assertRaisesRegex(ValueError, "changed"):
            mod.citation_map(self.tmp, sources)

    def test_explicit_ids_only(self):
        refs = ref() + ref("b", "10.5555/also") + ref("c") + ref("c") + '<ref id="d"/><ref/>'
        body = f'<p>Rain <italic>{bibr("a b a")}</italic><xref ref-type="fig">1</xref><fig>{bibr("a")}</fig> today</p><p>{bibr("a")}</p><sec><p>Snow{bibr("c d missing")}{bibr("")}</p></sec><boxed-text><p>Rain {bibr("a")}</p></boxed-text>'
        self.source.write_bytes(xml(body, refs))
        _, text, sources = mod.extract_jats(self.tmp)
        self.assertEqual(text["S"], {"P0001": "Rain today", "P0003": "Snow"})
        positions, counts = mod.citation_map(self.tmp, sources)
        self.assertEqual([p["article_doi"] for p in positions], ["10.5555/also", "10.5555/nt"])
        self.assertEqual(
            counts,
            dict(
                markers=4,
                explicit_ids=7,
                mapped=3,
                empty_text=1,
                ambiguous=1,
                no_doi=1,
                missing_rid=1,
                no_rid=1,
            ),
        )

    def test_examples_and_private_text(self):
        for mode, opts in [
            (
                "html",
                ["--queries", EX / "input.csv", "--articles", EX / "html", "--region", "story"],
            ),
            ("jats", ["--jats", EX / "jats"]),
            ("private", ["--jats", EX / "jats", "--include-text"]),
        ]:
            dest = self.tmp / mode
            main(["locate", *map(str, opts), "--out", str(dest)])
            view = (dest / "locate.html").read_text(encoding="utf-8")
            self.assertEqual("fewer people" in view, mode == "private")
            self.assertIn("font-src data:", view)
            self.assertIn("Lucide Icons", view)
            self.assertNotIn("fewer people", (dest / "counts.json").read_text(encoding="utf-8"))
            self.assertTrue((dest / "documents.json").exists())
            self.assertEqual((dest / "citations.csv").exists(), mode != "html")
            if mode != "html":
                with (dest / "citations.csv").open(encoding="utf-8-sig") as f:
                    records = list(csv.DictReader(f))
                self.assertEqual(records[0]["locator"], "Report01 / P0001")
                self.assertEqual(json.loads((dest / "summary.json").read_text())["citations"], 1)
                self.assertIn('"cited":["P0001"]', view)
        self.assertEqual(
            (self.tmp / "html/ranked.csv").read_bytes(), (self.tmp / "jats/ranked.csv").read_bytes()
        )

    def test_incompatible_cli_options(self):
        for args in [
            ["--jats", "xml", "--region", "box"],
            ["--jats", "xml", "--articles", "body"],
            ["--queries", "titles"],
            ["--queries", "titles", "--passages", "p", "--region", "box"],
        ]:
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(["locate", *args, "--out", str(self.tmp / "fail")])
            self.assertFalse((self.tmp / "fail").exists())
