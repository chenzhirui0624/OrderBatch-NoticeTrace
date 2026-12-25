"""Contract checks for article-only benchmarking, publisher XML and editorial work.

All examples in this file use invented identifiers and texts, never study data.
"""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from noticetrace import desk, desk_report, jats
from noticetrace.__main__ import main
from noticetrace.anchors import scan
from noticetrace.audit import audit, cr_status
from noticetrace.collect import crossref, doi, read_pairs, search
from noticetrace.evaluate import checked_routes, evaluate
from noticetrace.follow import article_candidates, assemble

A, N, B, X, F = "10.1234/a", "10.1234/n", "10.1234/b", "10.1234/x", "10.1234/f"
NOW = "2026-12-22T03:00:00+00:00"


def row(r, num, *links):
    return {
        "pmid": str(num),
        "doi": r,
        "relations": [dict(source="MED", type=t, id=str(v)) for t, v in links],
        "date": "2025-08-26",
    }


def cr(key, edges=None, code=200):
    return {
        "DOI": key,
        "status": code,
        "time": NOW,
        "updated-by": [dict(DOI=d, type=t) for d, t in edges or []],
        "update-to": [],
    }


def sample():
    med = {
        "1": row(A, 1, ("Erratum in", 2), ("Erratum in", 3)),
        "2": row(N, 2, ("Erratum for", 1)),
        "3": row("", 3),
    }
    data = {A: cr(A, [(A, "new_version"), (X, "erratum")]), N: cr(N), X: cr(X), B: cr(B, code=503)}
    seeds = article_candidates([A, B], med, data)
    return assemble(seeds, med, data, [dict(time=NOW)], "Synthetic test")


def xml(links, dates="", extra="", kind="correction"):
    refs = "".join(
        f'<related-article related-article-type="{rel}" xlink:href="{href}"/>'
        for rel, href in links
    )
    return (
        f'<article xmlns:xlink="http://www.w3.org/1999/xlink" article-type="{kind}"><front><article-meta>'
        f'<article-id pub-id-type="doi">{N}</article-id>{dates}{refs}{extra}</article-meta></front>'
        f"<body><p>DOI {B}</p></body></article>"
    ).encode()


def pubday(attrs="pub-type='epub'", day=5):
    return f"<pub-date {attrs}><day>{day}</day><month>2</month><year>2025</year></pub-date>"


class Local(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.root = Path(tmp.name)
        self.addCleanup(tmp.cleanup)
        guard = patch(
            "noticetrace.collect.urlopen", side_effect=AssertionError("network in offline workflow")
        )
        guard.start()
        self.addCleanup(guard.stop)
        self.snap = sample()
        self.save("snap.json", json.dumps(self.snap))
        self.items = self.save(
            "items.csv",
            f"item_id,published,article_doi,locator\nS1,2025-08-20,{A},Sample\nS2,,{B},Next\n",
        )
        self.events = self.save(
            "events.csv",
            f"article_doi,notice_doi,notice_date,event_date\n{A},{N},2025-08-26,2025-08-24\n",
        )

    def save(self, name, body):
        path = self.root / name
        path.write_text(body, encoding="utf-8")
        return path

    def command(self, *args):
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            main([str(x) for x in args])


class Benchmark(Local):
    def test_recovered_and_unrecovered_keep_full_denominator(self):
        rows, extra, s = evaluate(self.snap, [(A, N), (A, X), (B, F)])
        self.assertEqual(s["routes"], {"MED": 1, "Crossref": 1, "neither": 1})
        self.assertEqual(s["found"], 2)
        self.assertEqual(s["reference_pairs"], 3)
        self.assertEqual(
            (s["via_med"], s["cr_literal"], s["cr_first"], s["via_crossref"]), (1, 0, 0, 1)
        )
        self.assertEqual(rows[-1]["cr_first"], "")
        self.assertEqual(rows[0]["med_unresolved_pmids"], "3")
        self.assertEqual(extra, [])

    def test_only_approved_seeds(self):
        for refs in ([], [(N, A)]):
            with self.assertRaises(ValueError):
                evaluate(self.snap, refs)

    def test_tamper_missing_route(self):
        self.snap["discovery"][0]["via"] = ["Crossref"]
        with self.assertRaises(ValueError):
            checked_routes(self.snap)

    def test_tamper_seed(self):
        self.snap["seeds"][0]["target_dois"] = []
        with self.assertRaises(ValueError):
            checked_routes(self.snap)

    def test_incompatible_input(self):
        self.snap["meta"].pop("origin")
        with self.assertRaises(ValueError):
            checked_routes(self.snap)

    def test_extras_not_reclassified(self):
        _, extra, stats = evaluate(self.snap, [(A, N)])
        self.assertEqual(stats["additional_pairs"], 1)
        self.assertEqual(extra[0]["notice_doi"], X)

    def test_cli(self):
        refs = self.save("references.csv", f"article_doi,notice_doi\n{A},{N}\n")
        self.command("evaluate", self.root / "snap.json", refs, "--out", self.root / "eval")
        self.assertEqual(json.loads((self.root / "eval/summary.json").read_text())["via_med"], 1)
        with self.assertRaises(SystemExit):
            self.command("evaluate", self.root / "snap.json", refs, "--out", self.root / "eval")

    def test_workload_distinct_inputs_not_pairs(self):
        from noticetrace.evaluate import workload

        rows, extra, s = evaluate(self.snap, [(A, N), (A, X)])
        self.assertEqual((s["queries"], s["inputs_with_candidates"], s["med_unique"]), (2, 1, 1))
        self.assertEqual(s["cr_usable_inputs"], 1)
        self.assertEqual(s["inputs_without_candidates"], 1)
        self.assertEqual(s["inputs_with_unresolved_pmids"], 1)
        a, b = workload(self.snap, rows, extra)
        self.assertEqual((a["candidates"], b["candidates"]), ("2", "0"))
        self.assertEqual((b["cr_usable"], b["reference_pairs"]), ("0", "0"))

    def test_only_unmatched_queries_are_not_negatives(self):
        rows, extra, s = evaluate(self.snap, [(B, F)])
        self.assertEqual(s["inputs_with_candidates"], 1)
        self.assertEqual(len(extra), 2)
        self.assertEqual(rows[0]["route"], "neither")

    def test_unresolvable_med_target(self):
        self.snap["med"]["1"]["relations"].append({"id": "", "type": "Erratum in", "source": "MED"})
        self.assertEqual(evaluate(self.snap, [(A, N)])[2]["med_links_without_pmid"], 1)
        self.assertIn(
            "without PMID", desk.queue(self.snap, desk.sources(self.items))[0]["lookup_notes"]
        )

    def test_audit_rejects_inconsistent_ledger(self):
        self.snap["discovery"] = []
        self.save("bad.json", json.dumps(self.snap))
        with self.assertRaises(SystemExit):
            self.command("audit", self.root / "bad.json", "--out", self.root / "report")
        self.assertFalse((self.root / "report").exists())

    def test_signed_lags_and_spreadsheet_text(self):
        from noticetrace.__main__ import table

        vals = [
            {"notice_minus_item_days": "-11", "note": "-12"},
            {"notice_minus_item_days": "-2-4", "note": "@alert"},
        ]
        path = self.root / "queue.csv"
        table(path, vals, list(vals[0]))
        self.assertEqual(
            path.read_text(encoding="utf-8-sig").splitlines()[1:], ["-11,'-12", "'-2-4,'@alert"]
        )

    def test_one_day_label(self):
        from noticetrace.desk_report import render

        rows = desk.queue(self.snap, desk.sources(self.items))
        rows[0]["notice_minus_item_days"] = "-1"
        row = render(rows, desk.summary(rows))
        self.assertIn("1 day<", row)
        self.assertNotIn("1 days<", row)


class JATS(Local):
    def test_uri_and_multiple(self):
        raw = xml(
            [
                ("corrected-article", "info:doi/" + A),
                ("corrected-article", B.upper()),
                ("correction-forward", F),
                ("corrected-article", A),
            ]
        )
        meta, pairs = jats.inspect(raw)
        self.assertEqual([r["article_doi"] for r in pairs], [A, B])
        self.assertEqual((meta["status"], meta["date_status"]), ("included", "unknown"))

    def test_no_title_guess(self):
        for raw in [xml([]), xml([("commentary", A)]), xml([("corrected-article", N)])]:
            self.assertEqual(jats.inspect(raw)[0]["status"], "no_explicit_doi_target")

    def test_bad_typed_target(self):
        info, rs = jats.inspect(xml([("corrected-article", A), ("corrected-article", "PMC222")]))
        self.assertEqual(info["status"], "partial")
        self.assertEqual(len(rs), 1)

    def test_distinct_day_encodings(self):
        for attrs in ["pub-type='epub'", "publication-format='electronic' date-type='publication'"]:
            info, rs = jats.inspect(xml([("corrected-article", A)], pubday(attrs)))
            self.assertEqual(info["date_status"], "exact")
            self.assertEqual(rs[0]["notice_date"], "2025-02-05")

    def test_print_date_and_conflict(self):
        for dates, state in [
            (pubday("pub-type='ppub'"), "unknown"),
            (pubday(day=30), "unknown"),
            (pubday() + pubday(day=7), "conflicting"),
        ]:
            info, rs = jats.inspect(xml([("corrected-article", A)], dates))
            self.assertEqual(info["date_status"], state)
            self.assertEqual(rs[0]["notice_date"], "")

    def test_invalid_documents(self):
        for bad, state in [
            (b"<bad", "unreadable"),
            (xml([], kind="research-article"), "unsupported_document"),
            (
                xml([], extra=f'<article-id pub-id-type="doi">{B}</article-id>'),
                "no_unique_notice_doi",
            ),
            (b'<!ENTITY test "value">', "unsupported_entity_declaration"),
        ]:
            self.assertEqual(jats.inspect(bad)[0]["status"], state)

    def test_conflicting_records(self):
        for day in (1, 2):
            (self.root / f"{day}.xml").write_bytes(xml([("corrected-article", A)], pubday(day=day)))
        with self.assertRaises(ValueError):
            jats.extract_directory(self.root)

    def test_cli_events_interoperability(self):
        with self.assertRaises(ValueError):
            jats.extract_directory(self.root)
        (self.root / "a.xml").write_bytes(xml([("corrected-article", A)]))
        self.command("jats", self.root, "--out", self.root / "xml")
        file = self.root / "xml/publisher_pairs.csv"
        self.assertEqual(read_pairs(file), [(A, N)])
        self.assertEqual(
            desk.queue(self.snap, desk.sources(self.items), file)[0]["evidence"], "both"
        )


class Desk(Local):
    def test_export_identifiers_only(self):
        src = self.save(
            "extra.csv",
            f"item_id,article_doi,locator,private\nR1,{A},Test,Confidential\nR2,{A.upper()},Second,Private\n",
        )
        self.command("origins", src, "--out", self.root / "ids")
        self.assertEqual((self.root / "ids").read_text(), A + "\n")

    def test_item_join_and_unresolved(self):
        q = desk.queue(self.snap, desk.sources(self.items), self.events)
        self.assertEqual([r["evidence"] for r in q], ["both", "index", "none"])
        self.assertIn("unavailable", q[2]["lookup_notes"])
        self.assertIn("3", q[0]["lookup_notes"])
        self.assertEqual(q[0]["event_date"], "2025-08-24")
        self.assertEqual(q[0]["notice_minus_item_days"], "6")
        self.assertEqual(q[0]["other_types"], "new_version")
        self.assertEqual(q[1]["date_state"], "unknown")

    def test_offline_event_no_retrieval_credit(self):
        e = self.save("only.csv", f"article_doi,notice_doi\n{B},{F}\n")
        q = desk.queue(self.snap, desk.sources(self.items), e)
        self.assertEqual((q[2]["route"], q[2]["evidence"]), ("", "local"))
        self.assertEqual(evaluate(self.snap, [(B, F)])[2]["found"], 0)

    def test_date_conflict(self):
        self.assertEqual(desk._dates("2025-01-01", "2025-01-02", "2025-01-03"), ("conflict", ""))
        self.assertEqual(desk._dates("2025-01-02", "", "2025-01-01"), ("before", "-1"))
        self.assertEqual(desk._dates("2025-01-01", "2025-01-01", ""), ("same_day", "0"))

    def test_id_check(self):
        for row in [f"i,{A},a\ni,{B},b", f"i,{A},", f"i,{A},b,extra", "i,invalid,a", ""]:
            with self.assertRaises(ValueError):
                desk.sources(self.save("extra.csv", "item_id,article_doi,locator\n" + row))

    def test_unqueried_claim(self):
        items = desk.sources(self.items)
        items[0]["article_doi"] = X
        with self.assertRaises(ValueError):
            desk.queue(self.snap, items)

    def test_event_rejection(self):
        for rows in [f"{A},{N}\n{A},{N}", f"{A},{A}", f"{X},{F}"]:
            p = self.save("bad.csv", "article_doi,notice_doi\n" + rows)
            with self.assertRaises(ValueError):
                desk.queue(self.snap, desk.sources(self.items), p)

    def test_escape_and_identity(self):
        rows = desk.queue(self.snap, desk.sources(self.items))
        stats = desk.summary(rows)
        rows[0]["locator"] = "<script>secret()</script>"
        self.assertNotEqual(stats["identity"], desk.summary(rows)["identity"])
        html = desk_report.render(rows, desk.summary(rows))
        self.assertNotIn("<script>secret()", html)
        self.assertIn("&lt;script&gt;", html)

    def test_cli(self):
        path = self.root / "desk"
        self.command(
            "desk", self.root / "snap.json", self.items, "--events", self.events, "--out", path
        )
        self.assertEqual(json.loads((path / "summary.json").read_text())["queue_rows"], 3)
        self.assertIn("NoticeTrace-progress.json", (path / "desk.html").read_text(encoding="utf-8"))

    def test_reject_bad_link(self):
        p = self.save(
            "bad.csv", f"item_id,article_doi,locator,item_url\ni,{A},p,javascript:alert(1)\n"
        )
        with self.assertRaises(ValueError):
            desk.sources(p)


class Handling(Local):
    def test_doi_links(self):
        self.assertEqual(
            doi("https://doi.org/10.1234%2FAB%3F.%23x?tracking=app#fn"), "10.1234/ab?.#x"
        )
        self.assertEqual(doi("10.1234/AB?.#xy"), "10.1234/ab?.#xy")
        self.assertEqual(doi("https://doi.org/10.1234/abc%252Ftest"), "10.1234/abc%2ftest")
        self.assertEqual(doi("https://doi.org/10.1234/%FF"), "")
        self.assertEqual(doi("https://doi.org/10.1234/%2e%2e/d"), "")

    def test_bad_result_sets(self):
        item = {"source": "MED", "pmid": "4"}
        for data in [
            [],
            {"hitCount": 0, "resultList": None},
            {"hitCount": 0, "resultList": {}, "error": "query"},
            {"hitCount": 1, "resultList": {"result": [None]}},
            {"hitCount": 1, "resultList": {"result": [dict(item, commentCorrectionList=None)]}},
        ]:
            with (
                patch("noticetrace.collect.get", return_value=dict(status=200, data=data)),
                self.assertRaises((RuntimeError, ValueError)),
            ):
                list(search("", None, []))

    def test_failed_projection(self):
        self.assertEqual(
            cr_status({"status": 200, "DOI": A, "updated-by": [None]}, A, N, "updated-by"),
            "unavailable",
        )
        with patch("noticetrace.collect.get", return_value={"status": 200, "data": []}):
            self.assertNotIn("DOI", crossref(A, None))

    def test_mixed_mapping(self):
        self.snap["med"]["1"]["pmid"] = "4"
        with self.assertRaises(ValueError):
            audit(self.snap)

    def test_ambiguous_header(self):
        p = self.save("r.csv", f"article_doi,article_doi,notice_doi\n{A},{B},{N}\n")
        with self.assertRaises(ValueError):
            read_pairs(p)

    def test_bad_anchor_target(self):
        with self.assertRaises(ValueError):
            scan(b"", "https://example.org", N, "https://doi.org/" + B)
