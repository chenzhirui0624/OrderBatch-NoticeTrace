"""Title observations support comparisons without changing any typed links."""

import csv
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from noticetrace import genres, identifiers, jats
from noticetrace.__main__ import main
from noticetrace.title_observations import check_titles, compare

EX = Path(__file__).resolve().parents[1] / "examples"
P = EX / "pathways"


class TitleTests(unittest.TestCase):
    def test_state(self):
        name = "Five words are enough here"
        self.assertEqual(
            compare(
                "CORRIGENDUM to: Five words are enough here!", "<i>Five</i> words are enough here"
            ),
            "equal",
        )
        self.assertEqual(compare(name, name + " now"), "different")
        self.assertEqual(compare("Correction to four", name), "insufficient")
        self.assertEqual(compare(name, "Four words are here"), "insufficient")

    def test_inputs(self):
        doc = [dict(file="a", title="Five words are enough here")]
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "titles.csv"
            path.write_text("article_doi,title\n10.1111/z,unrelated material\n", encoding="utf-8")
            signals = [
                dict(
                    file="a",
                    document_doi="10.1111/a",
                    position="1",
                    href_doi="10.1111/b",
                    mapped_doi="",
                    object_dois="10.1111/b | 10.1111/c",
                )
            ]
            rows = check_titles(doc, signals, path)
            self.assertEqual([r["roles"] for r in rows], ["href_doi | object_dois", "object_dois"])
            self.assertTrue(all(r["title_state"] == "not_supplied" for r in rows))
            path.write_text(
                path.read_text(encoding="utf8") + "10.1111/Z,conflict\n", encoding="utf8"
            )
            with self.assertRaisesRegex(ValueError, "Duplicate candidate"):
                check_titles(doc, signals, path)

    def test_legacy_alias_and_conflict(self):
        folder = EX / "repeated/xml"
        log, pairs = jats.extract_directory(folder)
        self.assertEqual(len(pairs), 58)
        data = json.loads((P / "follow.json").read_text(encoding="utf8"))
        rel = identifiers.evidence(folder, log, data)
        aliases = [x for x in rel if x["scheme"] == "pubmed"]
        self.assertEqual(len(aliases), 8)
        self.assertTrue(
            all(x["identifier_state"] == "same_pmid" and not x["href_doi"] for x in aliases)
        )
        r = next(x for x in rel if x["file"] == "M040.xml")
        self.assertEqual(
            (r["identifier_state"], r["link_routes"], r["object_routes"]),
            ("different_doi", "Crossref+MED", "no_candidate"),
        )
        out = check_titles(genres.ledger(folder, log), rel, P / "target_titles.csv")
        self.assertEqual(
            [x["title_state"] for x in out if x["file"] == "M040.xml"], ["different", "equal"]
        )

    def test_title_export(self):
        with TemporaryDirectory() as tmp:
            dst = Path(tmp) / "tables"
            main(
                [
                    "jats",
                    str(EX / "repeated/xml"),
                    "--title-file",
                    str(P / "target_titles.csv"),
                    "--targets",
                    str(EX / "repeated/buttons.csv"),
                    "--out",
                    str(dst),
                ]
            )
            with (dst / "title_checks.csv").open(encoding="utf-8-sig", newline="") as fp:
                entries = list(csv.DictReader(fp))
            self.assertEqual(len(entries), 67)
            with (dst / "publisher_pairs.csv").open(encoding="utf-8-sig", newline="") as fp:
                self.assertEqual(len(list(csv.DictReader(fp))), 58)
            view = (dst / "target_checks.html").read_text(encoding="utf-8")
            self.assertIn("Riboflavin Transporters", view)
            self.assertIn("title_observations", view)
