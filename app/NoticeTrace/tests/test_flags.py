"""Synthetic tests of separate update evidence, including misleading link types."""

import csv
import json

from test_workflows import A, Local, N, X, cr

from noticetrace import desk, desk_report
from noticetrace.audit import audit
from noticetrace.flags import entries, inspect


class Flags(Local):
    def read(self):
        rows, _ = audit(self.snap)
        return inspect(self.snap, rows)

    def test_ordinary_multiplicity_is_not_conflict(self):
        self.snap["crossref"][A] = cr(A, [(N, "erratum"), (N, "correction"), (X, "corrigendum")])
        self.assertEqual(self.read()[0], [])

    def test_update_of_the_notice_not_article(self):
        self.snap["crossref"][N] = cr(N, [(N, "withdrawal"), (X, "erratum")])
        self.snap["med"]["2"]["relations"].append(dict(id="5", type="Retraction in", source="MED"))
        rows, _, stats = self.read()
        self.assertEqual(stats["flagged_pairs"], 1)
        self.assertEqual([r["flag"] for r in rows], ["notice_update"] * 3)
        self.assertEqual([r["raw_target"] for r in rows], [N, X, "5"])
        self.assertEqual(rows[-1]["entry"], "2")
        out = desk.queue(self.snap, desk.sources(self.items))
        self.assertEqual(out[0]["review_flags"], "notice_update")
        self.assertIn("notice has its own update", desk_report.render(out, desk.summary(out)))

    def test_directional_mixed_labels_preserve_raw_data(self):
        self.snap["crossref"][A] = cr(A, [(X, "erratum"), (X, "Retraction")])
        self.snap["crossref"][X]["update-to"] = [
            {"DOI": A, "type": "correction", "source": "publisher"}
        ]
        rows, decorated, stats = self.read()
        self.assertEqual(
            stats["kinds"],
            {"mixed_labels": 1, "article_status": 2, "notice_update": 0, "cross_index_status": 0},
        )
        self.assertEqual(stats["flagged_pairs"], 2)
        edges = [v for v in rows if v["flag"] == "mixed_labels"]
        self.assertEqual(
            [(v["field"], v["raw_type"]) for v in edges],
            [("updated-by", "erratum"), ("updated-by", "Retraction"), ("update-to", "correction")],
        )
        self.assertEqual(edges[-1]["source"], "publisher")
        self.assertEqual(decorated[-1]["pair_class"], "both")
        self.assertNotIn("mixed_labels", decorated[0]["_flags"])

    def test_different_target_and_marker(self):
        self.snap["crossref"][A] = cr(A, [(N, "retraction"), (X, "erratum")])
        self.snap["med"]["1"]["relations"].append(
            dict(id="8", type="Expression of concern in", source="MED")
        )
        rows, _, stats = self.read()
        self.assertEqual(stats["kinds"]["mixed_labels"], 0)
        self.assertEqual(
            {v["raw_target"] for v in rows if v["flag"] != "cross_index_status"}, {N, "8"}
        )
        self.assertEqual(
            {v["raw_target"] for v in rows if v["flag"] == "cross_index_status"}, {N, "1", "2"}
        )

    def test_reject_unavailable_projection(self):
        self.snap["crossref"][A] = cr(A, [(N, "retraction")], 503)
        self.assertEqual(list(entries(self.snap, A, "updated-by")), [])
        self.snap["crossref"][A] = cr(X, [(N, "retraction")])
        self.assertEqual(list(entries(self.snap, A, "updated-by")), [])
        self.snap["crossref"][A] = cr(A)
        self.snap["crossref"][A]["updated-by"] = [None]
        self.assertEqual(list(entries(self.snap, A, "updated-by")), [])

    def test_csv_and_html_escape(self):
        self.snap["crossref"][N] = cr(N, [(N, "<bad>")])
        path = self.save("update.json", json.dumps(self.snap))
        dest = self.root / "out"
        self.command("audit", path, "--out", dest)
        with (dest / "review_flags.csv").open(encoding="utf-8-sig") as f:
            self.assertEqual(list(csv.DictReader(f))[0]["raw_type"], "<bad>")
        text = (dest / "report.html").read_text(encoding="utf-8")
        self.assertIn("&lt;bad&gt;", text)
        self.assertNotIn("<bad>", text)
        self.assertIn('id="flag"', text)
