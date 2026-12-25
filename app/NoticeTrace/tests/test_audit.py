"""All fixtures here are synthetic and intentionally adversarial."""

import json
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from noticetrace.__main__ import export, main
from noticetrace.audit import audit, changes, classify, cr_status, summarize
from noticetrace.collect import doi, read_pairs, search

A, N, X = "10.1234/a", "10.1234/n", "10.1234/x"


def record(identifier, **fields):
    return {"DOI": identifier, "status": 200, "update-to": [], "updated-by": [], **fields}


def edge(target, tag="correction"):
    return {"DOI": target, "type": tag, "source": "publisher"}


def fixture():
    return {
        "schema": 1,
        "meta": {"query": "synthetic", "n_notices": 1},
        "notices": {
            "2": {
                "pmid": "2",
                "doi": N,
                "journal": "=12",
                "relations": [{"type": "Erratum for", "source": "MED", "id": "1"}],
            }
        },
        "articles": {
            "1": {
                "pmid": "1",
                "doi": A,
                "relations": [{"type": "Erratum in", "source": "MED", "id": "2"}],
            }
        },
        "crossref": {
            A: record(A, **{"updated-by": [edge(N)]}),
            N: record(N, **{"update-to": [edge(A)]}),
        },
    }


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.d = fixture()

    def row(self):
        return audit(self.d)[0][0]

    def test_normalize_preserve_punctuation(self):
        for val in ["  doi: 10.1234/Ab(2); ", "https://dx.doi.org/10.1234/AB(2);"]:
            self.assertEqual(doi(val), "10.1234/ab(2);")
        for val in ["10.1/x", "10.1111/", None, "10.9999/X Y"]:
            self.assertEqual(doi(val), "")

    def test_crossref_relations(self):
        for tag in ("Erratum", "correction", "corrigendum"):
            self.d["crossref"][A]["updated-by"] = [edge(X), edge(N, "retraction"), edge(N, tag)]
            self.assertEqual(self.row()["pair_class"], "both")

    def test_wrong_type(self):
        self.d["crossref"][A]["updated-by"] = [edge(N, "retraction"), edge(X)]
        self.assertEqual(self.row()["cr_article"], "other_type")
        self.assertEqual(self.row()["pair_class"], "notice_only")

    def test_wrong_target(self):
        self.d["crossref"][N]["update-to"] = [edge(X)]
        self.assertEqual(self.row()["cr_notice"], "other_target")
        self.assertEqual(self.row()["pair_class"], "article_only")

    def test_missing_field_on_valid_projected_record(self):
        self.d["crossref"] = {A: record(A), N: record(N)}
        self.assertEqual(self.row()["pair_class"], "neither")
        self.assertEqual(self.row()["cr_notice"], "absent")

    def test_failures(self):
        for rec in [None, {"status": 404}, {"status": 429}, record(X), {"DOI": A, "status": 200}]:
            self.assertEqual(cr_status(rec, A, N, "updated-by"), "unavailable")
        self.assertEqual(classify("unavailable", "absent"), "unassessable")

    def test_missing_article(self):
        self.d["articles"] = {}
        self.assertEqual(self.row()["epmc_article"], "unavailable")
        self.assertEqual(self.row()["pair_class"], "unassessable")

    def test_missing_target_doi(self):
        self.d["crossref"][A]["updated-by"] = [{"type": "erratum"}]
        self.assertEqual(self.row()["cr_article"], "unresolved")

    def test_doi_self_reference(self):
        self.d["notices"]["2"]["doi"] = A
        self.assertEqual(self.row()["pair_class"], "unassessable")

    def test_multiple_and_duplicate_relations(self):
        links = self.d["notices"]["2"]["relations"]
        links.extend([links[0], {**links[0], "id": "3"}, {**links[0], "source": "PPR", "id": "87"}])
        rows, excluded = audit(self.d)
        self.assertEqual([r["article_pmid"] for r in rows], ["1", "3"])
        self.assertEqual(summarize(rows, excluded)["paired_cr_assessable"], 1)

    def test_unlinked(self):
        self.d["notices"]["2"]["relations"] = []
        rows, excluded = audit(self.d)
        self.assertEqual((len(rows), len(excluded)), (0, 1))

    def test_article_must_name_right_pmid(self):
        self.d["articles"]["1"]["relations"][0]["id"] = "7"
        self.assertEqual(self.row()["epmc_article"], "other_target")

    def test_external_ambiguous(self):
        self.d.update(
            meta={"mode": "pairs"},
            pairs=[[A, N]],
            med={"1": self.d["articles"]["1"], "2": self.d["notices"]["2"]},
        )
        self.assertEqual(self.row()["epmc_article"], "match")
        self.d["med"]["3"] = {**self.d["med"]["1"], "pmid": "3"}
        self.assertEqual(self.row()["epmc_article"], "unresolved")
        self.assertEqual(self.row()["pair_class"], "both")

    def test_diff(self):
        other = deepcopy(self.d)
        self.assertEqual(list(changes(self.d, other)), [])
        other["crossref"][A]["updated-by"] = []
        self.assertIn("pair_class", [r["field"] for r in changes(self.d, other)])
        other["notices"] = {}
        self.assertEqual(list(changes(self.d, other))[0]["field"], "in_frame")

    def test_csv(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "in.csv"
            path.write_text(f"article_doi,notice_doi\n{A},{N}\n{A},{N}\n")
            self.assertEqual(read_pairs(path), [(A, N)])
            path.write_text(f"article_doi,notice_doi\n{A},{A}\n")
            with self.assertRaises(ValueError):
                read_pairs(path)

    def test_cli_replay_and_write_protection(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "in.json"
            path.write_text(json.dumps(self.d))
            with patch("builtins.print"):
                main(["audit", str(path), "--out", tmp])
            self.assertIn("'=12", (Path(tmp) / "pairs.csv").read_text(encoding="utf-8-sig"))
            with self.assertRaises(FileExistsError):
                export(self.d, tmp)

    def test_med_failure_aborts(self):
        with patch("noticetrace.collect.get", return_value={"status": 500, "data": {}}):
            with self.assertRaises(RuntimeError):
                list(search("query", None, []))

    def test_bad_schema(self):
        with self.assertRaises(ValueError):
            audit({"schema": 2})

    def test_reordered_relation_arrays(self):
        self.d["crossref"][A]["updated-by"].append(edge(X))
        copy = deepcopy(self.d)
        copy["crossref"][A]["updated-by"].reverse()
        self.assertEqual(list(changes(self.d, copy)), [])
        self.assertEqual(audit(copy)[0][0]["cr_article_targets"], X + ";" + N)
        from noticetrace.compare import compare

        evidence = compare(copy, audit(copy)[0])[0][0]
        self.assertEqual(
            (evidence["first_doi"], evidence["first_type"], evidence["first"]),
            (X, "correction", "0"),
        )

    def test_missing_update_type(self):
        self.d["crossref"][A]["updated-by"] = [{"DOI": N}]
        self.assertEqual(self.row()["cr_article"], "unresolved")

    def test_med_other_relation(self):
        self.d["articles"]["1"]["relations"][0]["type"] = "Comment in"
        self.assertEqual(self.row()["epmc_article"], "other_type")

    def test_partial_search_response(self):
        sample = {
            "status": 200,
            "data": {"hitCount": 2, "resultList": {"result": [{"pmid": "1", "source": "MED"}]}},
        }
        with patch("noticetrace.collect.get", return_value=sample):
            with self.assertRaises(RuntimeError):
                list(search("query", None, []))
