"""Check error states at import, alignment and replay boundaries."""

from unittest.mock import patch

from test_workflows import A, Local, N, row

from noticetrace import desk
from noticetrace.anchors import scan
from noticetrace.audit import audit, changes, med_status
from noticetrace.collect import read_pairs, search
from noticetrace.compare import compare
from noticetrace.evaluate import checked_routes
from noticetrace.follow import lookup
from noticetrace.reconcile import candidates
from noticetrace.report import _difference_filter
from noticetrace.review import join, publish


def dated():
    return {
        "schema": 1,
        "meta": {},
        "articles": {"1": row(A, 1)},
        "notices": {"2": row(N, 2, ("Erratum for", "1"))},
        "crossref": {},
    }


class Inputs(Local):
    def test_blank_or_extra_pair_cells(self):
        for body in ["", f"{A},{N},oops\n"]:
            with self.assertRaises(ValueError):
                read_pairs(self.save("p.csv", "article_doi,notice_doi\n" + body))

    def test_duplicate_or_misaligned_observations(self):
        for sample in [[], [{None: "x"}], [{"id": "P"}]]:
            with self.assertRaises(ValueError):
                join(self.snap, sample)
        p = self.save("dup.csv", "id,id\nP,P\n")
        with self.assertRaises(ValueError):
            publish(self.snap, p, self.root / "out")

    def test_corrupt_notice_mapping(self):
        for side, key in [("notices", "2"), ("articles", "1")]:
            data = dated()
            data[side][key]["pmid"] = "7"
            with self.assertRaises(ValueError):
                audit(data)

    def test_malformed_raw_relation_arrays(self):
        self.snap["crossref"][A]["updated-by"] = [None]
        self.assertTrue(all(r["cr_article"] == "unavailable" for r in audit(self.snap)[0]))

    def test_reject_unrelated_pairings(self):
        with self.assertRaises(ValueError):
            list(changes(dated(), self.snap))
        self.snap["pairs"] = [[A, A]]
        with self.assertRaises(ValueError):
            audit(self.snap)

    def test_unresolved_med_edges(self):
        self.assertEqual(med_status(None, "", "Erratum in"), "unresolved")
        self.assertEqual(med_status(row(A, 1, ("Erratum in", "")), "3", "Erratum in"), "unresolved")

    def test_invalid_search_keys(self):
        with self.assertRaises(ValueError):
            lookup(["not a DOI"], self.root, [])
        with self.assertRaises(ValueError):
            scan(b"", "https://example.org", "none", "")

    def test_journal_projection(self):
        base = {"source": "MED", "pmid": "123", "journalInfo": None, "doi": None}
        for extra in [{}, {"journalInfo": ["a"]}, {"firstPublicationDate": 2020}, {"doi": [A]}]:
            res = {
                "status": 200,
                "data": {"hitCount": 1, "resultList": {"result": [dict(base, **extra)]}},
            }
            with patch("noticetrace.collect.get", return_value=res):
                if extra:
                    with self.assertRaises(ValueError):
                        list(search("x", self.root, []))
                else:
                    self.assertEqual(list(search("x", self.root, []))[0]["journal"], "")

    def test_ledger_counts(self):
        for k in ["seed_count", "n_notices"]:
            self.snap["meta"][k] += 1
            with self.assertRaises(ValueError):
                checked_routes(self.snap)
            self.snap["meta"][k] -= 1

    def test_report_pair_alignment(self):
        pairs = audit(self.snap)[0]
        rows = compare(self.snap, pairs)[0]
        for data in [rows[:-1], rows[::-1]]:
            with self.assertRaises(ValueError):
                _difference_filter(pairs, data)

    def test_reconcile_bad_input_no_partial_file(self):
        with self.assertRaises(ValueError):
            list(candidates(self.snap, {}))
        d = dated()
        d["notices"]["2"]["relations"] = []
        xml = {"records": {"1": {}, "2": {"doi": [A]}}}
        with self.assertRaises(ValueError):
            list(candidates(d, xml))
        with self.assertRaises(SystemExit):
            self.command(
                "reconcile",
                self.root / "snap.json",
                self.root / "snap.json",
                "--out",
                self.root / "hint.csv",
            )
        self.assertFalse((self.root / "hint.csv").exists())
        with self.assertRaises(SystemExit):
            self.command(
                "reconcile", self.root / "snap.json", self.root / "snap.json", "--out", self.items
            )

    def test_desk_unexpected_fields_and_sources(self):
        bad = self.save("items_dup.csv", "item_id,locator,article_doi,item_id\n")
        with self.assertRaises(ValueError):
            desk.sources(bad)
        for url in ("javascript:invalid", "https://user@example.com"):
            path = self.save("alerts.csv", f"article_doi,notice_doi,source_url\n{A},{N},{url}\n")
            with self.assertRaises(ValueError):
                desk.queue(self.snap, desk.sources(self.items), path)

    def test_iso_days_only(self):
        with self.assertRaises(ValueError):
            desk._day("20250609")
