"""Provenance joins should never change the result of an article-only check."""

import csv
import json

from test_workflows import A, B, F, Local, N

from noticetrace.evaluate import evaluate
from noticetrace.score_report import attach


class LocalCredit(Local):
    def refs(self, rows):
        return self.save("refs.csv", "article_doi,notice_doi,case_id,journal,source_url\n" + rows)

    def test_join_and_escape(self):
        path = self.refs(
            f"{A},{N},C01,<special>,https://example.org/x?j=1&x=2\n{B},{F},C02,Test,\n"
        )
        out = self.root / "out"
        self.command("evaluate", self.root / "snap.json", path, "--out", out)
        html = (out / "comparison.html").read_text(encoding="utf-8")
        self.assertNotIn("<special>", html)
        self.assertIn("&lt;special&gt;", html)
        self.assertIn("j=1&amp;x=2", html)
        self.assertIn('data-class="miss"', html)
        with (out / "reference_results.csv").open(encoding="utf-8-sig") as f:
            r = list(csv.DictReader(f))
        self.assertEqual([i["case_id"] for i in r], ["C01", "C02"])
        self.assertEqual(json.loads((out / "summary.json").read_text(encoding="utf-8"))["found"], 1)

    def test_no_arbitrary_scheme(self):
        file = self.refs(f"{A},{N},C01,test,javascript:wrong\n")
        with self.assertRaises(SystemExit):
            self.command("evaluate", self.root / "snap.json", file, "--out", self.root / "results")
        self.assertFalse((self.root / "results").exists())

    def test_repeated_source_conflict(self):
        path = self.refs(f"{A},{N},C01,T,\n{A},{N},C02,T,\n")
        rows, _, _ = evaluate(self.snap, [(A, N)])
        with self.assertRaises(ValueError):
            attach(rows, path)

    def test_in_memory_source_is_unchanged(self):
        path = self.refs(f"doi:{A},{N},C01,T,\n")
        rows, _, _ = evaluate(self.snap, [(A, N)])
        revised = attach(rows, path)
        self.assertNotIn("journal", rows[0])
        self.assertEqual(revised[0]["journal"], "T")
