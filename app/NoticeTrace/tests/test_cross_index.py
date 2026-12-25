"""Status signals identify exact links, not whole topics or unrelated notices."""

import csv
import json

from test_workflows import A, Local, N, X, cr

from noticetrace import desk
from noticetrace.audit import audit
from noticetrace.flags import inspect
from noticetrace.follow import article_candidates, assemble


class PairStatus(Local):
    def bind(self, link="correction", article="Retraction in", notice="Retraction of"):
        self.snap["crossref"][A] = cr(A, [(N, link), (X, "erratum")])
        for pid, typ, other in (("1", article, "2"), ("2", notice, "1")):
            self.snap["med"][pid]["relations"] = [dict(source="MED", id=other, type=typ)]

    def refresh(self):
        med, provider = self.snap["med"], self.snap["crossref"]
        candidates = article_candidates(
            [s["article_doi"] for s in self.snap["seeds"]], med, provider
        )
        self.snap = assemble(candidates, med, provider, [], "Synthetic test")

    def flagged(self):
        rows = audit(self.snap)[0]
        details, display, summary = inspect(self.snap, rows)
        hits = [x for x in details if x["flag"] == "cross_index_status"]
        self.assertEqual(
            len({(x["article_doi"], x["notice_doi"]) for x in hits}),
            summary["kinds"]["cross_index_status"],
        )
        return hits

    def test_same_link_two_directions(self):
        self.bind()
        rows = self.flagged()
        self.assertEqual(
            [r["raw_type"] for r in rows], ["correction", "Retraction in", "Retraction of"]
        )
        self.assertTrue(all(r["notice_doi"] == N for r in rows))
        self.refresh()
        q = desk.queue(self.snap, desk.sources(self.items))
        self.assertEqual(
            [x["notice_doi"] for x in q if "cross_index_status" in x["review_flags"]], [N]
        )

    def test_only_the_notice_record_carries_the_status(self):
        self.bind(article="Comment in", notice="Expression of concern for")
        self.assertEqual([x["object"] for x in self.flagged()], ["article", "notice"])

    def test_reversed_roles_update_to_only(self):
        self.bind(link="addendum", article="Erratum in", notice="Erratum for")
        self.snap["crossref"][N]["update-to"] = [dict(type="withdrawal", DOI=A)]
        self.assertEqual([x["field"] for x in self.flagged()], ["update-to", "MED", "MED"])

    def test_withdrawn_notice_and_different_target(self):
        self.bind(article="Retraction in", notice="Retraction in")
        self.snap["med"]["1"]["relations"][0]["id"] = "33"
        self.assertFalse(self.flagged())

    def test_no_inference_from_unmapped_or_ambiguous_ids(self):
        self.bind()
        self.snap["med"]["1"]["doi"] = ""
        self.assertFalse(self.flagged())
        self.snap["med"]["1"]["doi"] = A
        self.snap["med"]["45"] = dict(self.snap["med"]["1"], pmid="45")
        self.assertFalse(self.flagged())

    def test_conflicting_crossref_evidence_not_all_mixed_labels(self):
        self.bind(article="Partial retraction in", notice="Partial retraction of")
        self.snap["crossref"][A]["updated-by"] += [dict(DOI=N, type="Addendum")]
        self.assertEqual(
            [x["raw_type"] for x in self.flagged()],
            ["correction", "Partial retraction in", "Partial retraction of"],
        )

    def test_complete_overlap_repeated_and_both_families(self):
        self.bind()
        self.snap["crossref"][A]["updated-by"] += [
            dict(DOI=N, type="retraction"),
            dict(DOI=N, type="correction"),
        ]
        self.snap["med"]["1"]["relations"].append(dict(source="MED", type="Erratum in", id="2"))
        self.assertEqual(len(self.flagged()), 6)

    def test_comment_and_foreign_record_are_not_status(self):
        self.bind(article="Comment in", notice="Comment on")
        self.snap["med"]["1"]["relations"].append(dict(source="PMC", type="Retraction in", id="2"))
        self.assertFalse(self.flagged())

    def test_inspectable_exports_and_no_suppression(self):
        self.bind()
        self.refresh()
        f = self.save("pair.json", json.dumps(self.snap))
        dest = self.root / "pairout"
        self.command("audit", f, "--out", dest)
        with (dest / "review_flags.csv").open(encoding="utf-8-sig") as f:
            self.assertEqual(
                sum(row["flag"] == "cross_index_status" for row in csv.DictReader(f)), 3
            )
        html = (dest / "report.html").read_text(encoding="utf-8")
        self.assertIn("cross_index_status", html)
        self.assertIn("Retraction of", html)
        self.assertIn("同一对文献", html)
        with (dest / "pairs.csv").open(encoding="utf-8-sig") as f:
            self.assertEqual({x["notice_doi"] for x in csv.DictReader(f)}, {N, X})
