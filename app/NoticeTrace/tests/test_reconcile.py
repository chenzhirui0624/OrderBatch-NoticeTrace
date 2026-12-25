import unittest

from noticetrace.audit import audit
from noticetrace.reconcile import candidates


class Candidates(unittest.TestCase):
    def setUp(self):
        self.a, self.n = "10.1000/article", "10.1000/notice"
        self.med = {
            "schema": 1,
            "meta": {},
            "articles": {},
            "notices": {"1": {"pmid": "1", "doi": self.n, "relations": []}},
            "crossref": {
                self.n: {
                    "DOI": self.n,
                    "status": 200,
                    "update-to": [{"type": "erratum", "DOI": self.a}],
                }
            },
        }
        self.xml = {
            "records": {
                "1": {"doi": [self.n], "ErratumFor_without_pmid": [{"doi_hints": [self.a]}]}
            }
        }

    def test_agreement_is_still_excluded(self):
        result = list(candidates(self.med, self.xml))
        self.assertEqual(result[0]["evidence"], "agreement")
        self.assertEqual(result[0]["disposition"], "review_required")
        self.assertEqual(audit(self.med)[0], [])

    def test_conflict(self):
        self.med["crossref"][self.n]["update-to"][0]["DOI"] = "10.1000/else"
        result = list(candidates(self.med, self.xml))
        self.assertEqual(len(result), 2)
        self.assertTrue(all(r["evidence"] == "conflict" for r in result))

    def test_different_frame(self):
        with self.assertRaises(ValueError):
            list(candidates(self.med, {"records": {}}))

    def test_no_hint_or_retraction(self):
        self.med["crossref"][self.n]["update-to"][0]["type"] = "retraction"
        self.xml["records"]["1"].pop("ErratumFor_without_pmid")
        self.assertEqual(list(candidates(self.med, self.xml))[0]["evidence"], "no_hint")
