"""Offline tests for article discovery, grouped acquisition and paired rule comparisons.

All identifiers and metadata in this module are synthetic.
"""

import csv
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import call, patch
from urllib.parse import parse_qs, urlsplit

from noticetrace import batch, compare, follow
from noticetrace.__main__ import main
from noticetrace.audit import audit

A, B, C = ("10.9999/article-" + v for v in "abc")
N, X, Y = ("10.9999/notice-" + v for v in "nxy")
STAMP = "2024-01-02T10:00:00+00:00"


def edge(target, kind="correction"):
    return {"DOI": target, "type": kind, "source": "publisher"}


def work(identifier, *, forward=(), reverse=(), status=200):
    return {
        "DOI": identifier,
        "status": status,
        "time": STAMP,
        "updated-by": list(forward),
        "update-to": list(reverse),
    }


def med(pmid, identifier, *targets, relation="Erratum in", date="2024-01-06"):
    return {
        "pmid": pmid,
        "doi": identifier,
        "date": date,
        "relations": [{"source": "MED", "type": relation, "id": t} for t in targets],
    }


def batch_result(items):
    return {"status": 200, "time": STAMP, "data": {"message": {"items": items}}}


class OfflineCase(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        # A regression that goes around the fixtures must never contact a real service.
        for stub in (
            patch("noticetrace.collect.urlopen", side_effect=AssertionError("network")),
            patch("noticetrace.batch.time.sleep"),
        ):
            stub.start()
            self.addCleanup(stub.stop)

    def cli(self, *args):
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            main(list(map(str, args)))

    def rows(self, name):
        with (self.root / "out" / name).open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))


class DiscoveryTests(OfflineCase):
    def test_seed_aliases_bom_sort_and_invalid_input(self):
        path = self.root / "seeds"
        path.write_text(
            f"\ufeff{B}\n\n DOI: {A.upper()} \nhttps://doi.org/{B}\n{A}\n", encoding="utf-8"
        )
        self.assertEqual(follow.read_seeds(path), [A, B])
        for invalid in ("", " \n", '10.9999/a"b', "10.9999/a\\b", "10.9999/../x", "not a DOI"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                path.write_text(invalid, encoding="utf-8")
                follow.read_seeds(path)

    def test_candidate_identity_ambiguity_and_direction(self):
        records = {
            "1": med("1", A, "9"),
            "2": med("2", A.upper(), "8"),
            "3": med("3", B, "7", relation="Erratum for"),
        }
        correct = work(
            A.upper(),
            forward=[
                edge(N, " Erratum "),
                edge(N.upper()),
                edge(A),
                edge("broken"),
                edge(X, "addendum"),
            ],
            reverse=[edge(Y)],
        )
        first, second = follow.article_candidates([A, B], records, {A: correct, B: work(B)})
        self.assertEqual((first["med_matches"], first["article_pmid"]), (2, ""))
        self.assertEqual(first["target_pmids"], [])
        self.assertEqual(first["target_dois"], [N])
        self.assertEqual((second["article_pmid"], second["target_pmids"]), ("3", []))
        self.assertTrue(second["cr_usable"])

    def test_unusable_crossref_must_not_create_candidates(self):
        for invalid in (
            work(B, forward=[edge(N)]),
            work(A, status=503, forward=[edge(N)]),
            {**work(A), "updated-by": None},
            {**work(A), "updated-by": [None]},
        ):
            with self.subTest(record=invalid):
                (item,) = follow.article_candidates([A], {}, {A: invalid})
                self.assertFalse(item["cr_usable"])
                self.assertEqual(item["target_dois"], [])

    def run_follow(self, seeds, records, works):
        path = self.root / "dois.txt"
        path.write_text("\n".join(seeds), encoding="utf-8")
        snapshot = self.root / "snapshot.json"

        def search(query, cache, log):
            log.append({"time": STAMP, "query": query})
            if "EXT_ID:" in query:
                return [r for r in records if "EXT_ID:" + r["pmid"] in query]
            # Include a spurious service hit to check exact DOI filtering.
            return [r for r in records if 'DOI:"' + r["doi"].lower() + '"' in query] + [
                med("99", Y)
            ]

        def get(url, cache):
            filters = parse_qs(urlsplit(url).query)["filter"][0].split(",")
            return batch_result([works[k[4:]] for k in filters])

        with (
            patch.object(follow, "search", side_effect=search),
            patch.object(batch, "get", side_effect=get),
        ):
            self.cli(
                "follow",
                path,
                "--cache",
                self.root / "cache",
                "--out",
                snapshot,
                "--label",
                "Synthetic input",
            )
        self.cli("audit", snapshot, "--out", self.root / "out")
        summary = json.loads((self.root / "out" / "summary.json").read_text(encoding="utf-8"))
        return json.loads(snapshot.read_text(encoding="utf-8")), summary

    def test_zero_candidates_retains_all_seeds_and_headers(self):
        snap, summary = self.run_follow([A, B], [], {A: work(A), B: work(B)})
        self.assertEqual(snap["pairs"], [])
        self.assertEqual(summary["seeds_without_candidates"], 2)
        self.assertEqual(summary["n_pairs"], 0)
        self.assertEqual([r["candidate_pairs"] for r in self.rows("seeds.csv")], ["0", "0"])
        for filename in ("pairs.csv", "discovery.csv", "sensitivity.csv"):
            self.assertEqual(self.rows(filename), [])
        self.assertEqual(summary["rules"]["notice"]["assessable"], 0)

    def test_crossref_only_discovery_and_reverse_direction(self):
        works = {
            A: work(A, forward=[edge(N, "erratum")], reverse=[edge(X)]),
            N: work(N, reverse=[edge(A, "corrigendum")]),
        }
        snap, stats = self.run_follow([A], [], works)
        self.assertEqual(
            snap["discovery"], [{"article_doi": A, "notice_doi": N, "via": ["Crossref"]}]
        )
        self.assertEqual(stats["paired_epmc_matches"], 0)
        self.assertEqual(stats["counts"]["pair_class"], {"both": 1})
        self.assertEqual(stats["counts"]["epmc_article"], {"unresolved": 1})

    def test_cli_rejects_invalid_input_before_collection(self):
        source = self.root / "invalid.txt"
        source.write_text(f"{A}\ninvalid DOI", encoding="utf-8")
        target = self.root / "invalid.json"
        with self.assertRaises(SystemExit) as exit_code:
            self.cli("follow", source, "--cache", self.root / "cache", "--out", target)
        self.assertEqual(exit_code.exception.code, 2)
        self.assertFalse(target.exists())

    def test_multiple_sources_and_shared_notice_cli_replay(self):
        records = [
            med("10", A, "20", "20", "21", "22", "23"),
            med("11", B, "20"),
            med("20", N, "10", "11", relation="Erratum for"),
            med("21", ""),
            med("22", X),
            med("24", X.upper()),
        ]
        works = {
            A: work(A, forward=[edge(N), edge(X, "corrigendum")]),
            B: work(B),
            C: work(C),
            N: work(N, reverse=[edge(A), edge(B)]),
            X: work(X),
        }
        snap, stats = self.run_follow([B, C, A, A.upper()], records, works)
        self.assertEqual(snap["pairs"], [[A, N], [A, X], [B, N]])
        self.assertNotIn("99", snap["med"])
        self.assertEqual((stats["seed_count"], stats["n_notices"], stats["n_pairs"]), (3, 2, 3))
        self.assertEqual(stats["query"], "Synthetic input")
        self.assertEqual(stats["seeds_without_candidates"], 1)
        self.assertEqual(
            stats["counts"]["pair_class"], {"both": 1, "article_only": 1, "notice_only": 1}
        )
        self.assertEqual(self.rows("seeds.csv")[0]["unresolved_pmids"], "21;23")
        self.assertEqual(self.rows("pairs.csv")[1]["epmc_notice"], "unresolved")
        self.assertEqual(
            [r["via"] for r in self.rows("discovery.csv")], ["Crossref;MED", "Crossref;MED", "MED"]
        )
        self.assertEqual(len(self.rows("sensitivity.csv")), 6)

    def test_empty_seed_array_exports_header_only(self):
        snap = follow.assemble([], {}, {}, [], "Empty replay fixture")
        path = self.root / "empty.json"
        path.write_text(json.dumps(snap), encoding="utf-8")
        self.cli("audit", path, "--out", self.root / "out")
        seed_csv = (self.root / "out" / "seeds.csv").read_text(encoding="utf-8-sig")
        self.assertIn("candidate_pairs", seed_csv)
        self.assertEqual(self.rows("seeds.csv"), [])


class ComparisonTests(OfflineCase):
    def test_distinct_targets_and_rule_scope(self):
        flags = compare.rule_flags([edge(Y), edge(N, "addendum"), edge(N, "retraction")], N)
        self.assertEqual(
            flags,
            {
                "n_entries": "3",
                "n_targets": "2",
                "literal": "0",
                "first": "0",
                "standard": "0",
                "with_addendum": "1",
                "any_type": "1",
                "any_target": "1",
            },
        )
        for kind in ("Erratum", " corrigendum "):
            flags = compare.rule_flags([edge(X), edge("doi:" + N.upper(), kind)], N)
            self.assertEqual([flags[k] for k in compare.RULES], ["0", "0", "1", "1", "1", "1"])

    def test_side_specific_denominators_and_blank_missing_cells(self):
        snap = {
            "schema": 1,
            "meta": {"mode": "pairs"},
            "pairs": [[A, N], [A, X], [B, Y]],
            "med": {},
            "crossref": {
                A: work(A, forward=[edge(N), edge(X, "addendum")]),
                B: work(B, status=404),
                N: work(N, forward=[edge(A)]),
                X: work(X, reverse=[edge(B), edge(A, "erratum")]),
                Y: work(Y, reverse=[edge(B, "")]),
            },
        }
        rows, _ = audit(snap)
        output, totals = compare.compare(snap, iter(rows))
        self.assertEqual(len(output), 6)
        self.assertEqual(
            totals["article"],
            dict(
                assessable=2,
                literal=1,
                first=1,
                standard=1,
                with_addendum=2,
                any_type=2,
                any_target=2,
                multiple_targets=2,
                other_target_only=1,
            ),
        )
        self.assertEqual(
            totals["notice"],
            dict(
                assessable=2,
                literal=0,
                first=0,
                standard=1,
                with_addendum=1,
                any_type=1,
                any_target=1,
                multiple_targets=1,
                other_target_only=0,
            ),
        )
        missing = [r for r in output if r["state"] in {"unresolved", "unavailable"}]
        self.assertEqual(len(missing), 2)
        self.assertTrue(
            all(r[k] == "" for r in missing for k in (*compare.RULES, "n_entries", "n_targets"))
        )
        rows[0]["cr_article"] = "absent"
        with self.assertRaises(ValueError):
            compare.compare(snap, rows)


class BatchTests(OfflineCase):
    def test_batch_falls_back_only_for_missing_duplicate_or_malformed(self):
        items = [
            {"DOI": A.upper(), "updated-by": [edge(N)]},
            work(B),
            work(B.upper()),
            {"DOI": C, "update-to": [None]},
            work(Y),
        ]
        with (
            patch.object(batch, "get", return_value=batch_result(items)),
            patch.object(batch, "crossref", side_effect=lambda d, _: work(d)) as single,
        ):
            result = batch.query_batch([A, B, C, X], self.root)
        self.assertEqual(set(result), {A, B, C, X})
        self.assertEqual(result[A]["updated-by"], [edge(N)])
        self.assertEqual(result[A]["update-to"], [])
        self.assertEqual(single.call_args_list, [call(k, self.root) for k in (B, C, X)])

    def test_invalid_batch_shape_and_mixed_duplicate(self):
        for items in (None, [None], [{"DOI": A, "update-to": None}, work(A)]):
            with (
                self.subTest(items=items),
                patch.object(batch, "get", return_value=batch_result(items)),
                patch.object(batch, "crossref", return_value=work(A)) as single,
            ):
                self.assertEqual(batch.query_batch([A], self.root), {A: work(A)})
                single.assert_called_once_with(A, self.root)

    def test_batch_error_ignores_stale_items_and_preserves_failed_singleton(self):
        response = {**batch_result([work(A, forward=[edge(N)])]), "status": 503}
        failure = {"status": 404, "time": STAMP}
        with (
            patch.object(batch, "get", return_value=response),
            patch.object(batch, "crossref", return_value=failure),
        ):
            self.assertEqual(batch.query_batch([A], self.root), {A: failure})

    def test_grouping_boundaries_and_unsafe_filter_values(self):
        ids = [f"10.9999/{i:02}" for i in range(37)]
        exceptions = [A + ",part", B + "x" * 90]
        with (
            patch.object(
                batch, "query_batch", side_effect=lambda keys, _: {k: work(k) for k in keys}
            ) as many,
            patch.object(batch, "crossref", side_effect=lambda d, _: work(d)) as single,
            redirect_stderr(StringIO()),
        ):
            result = batch.grouped(ids + exceptions + [ids[0], ""], self.root)
        self.assertEqual(sorted(result), sorted(ids + exceptions))
        self.assertEqual([len(c.args[0]) for c in many.call_args_list], [36, 1])
        self.assertEqual(single.call_args_list, [call(k, self.root) for k in exceptions])

    def test_calendar_cli_includes_empty_windows_and_checks_first_publication(self):
        def search(query, cache, log):
            log.append({"query": query, "time": STAMP})
            if "2024-01-06 TO 2024-01-07" in query:
                return [med("2", N, "1", relation="Erratum for")]
            return [med("1", A, "2")] if "EXT_ID:1" in query else []

        path = self.root / "calendar.json"
        with (
            patch.object(batch, "search", side_effect=search),
            patch.object(batch, "grouped", return_value={}) as cr,
        ):
            self.cli("calendar", 2024, "--cache", self.root, "--out", path)
        snap = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual([w["notices"] for w in snap["meta"]["windows"]], [1] + [0] * 11)
        self.assertIn("2024-12-06 TO 2024-12-07", snap["meta"]["windows"][-1]["query"])
        self.assertEqual(snap["articles"]["1"]["doi"], A)
        cr.assert_called_once_with({A, N}, self.root)
        with self.assertRaises(ValueError):
            batch.calendar_sample(2024, 5, 29, self.root)

    def test_calendar_rejects_duplicate_or_out_of_range_notice(self):
        first = med("2", N)
        for pages in ([[med("2", N, date="2024-01-08")]], [[first], [first]]):
            with (
                patch.object(batch, "search", side_effect=pages),
                redirect_stderr(StringIO()),
                self.assertRaises(RuntimeError),
            ):
                batch.calendar_sample(2024, 6, 7, self.root)
