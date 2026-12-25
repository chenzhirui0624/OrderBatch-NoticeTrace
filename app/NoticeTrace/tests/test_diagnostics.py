"""Check CLI operation, provider inconsistencies and rendering of multiple warnings."""

import io
import json
import runpy
import sys
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from urllib.error import HTTPError

from test_workflows import A, Local, N

from noticetrace import __version__, batch, collect, desk, desk_report, evaluate, report
from noticetrace.__main__ import main


class Inputs(TestCase):
    def test_cli_version(self):
        text = io.StringIO()
        with (
            patch.object(sys, "argv", ["noticetrace", "--version"]),
            redirect_stdout(text),
            self.assertRaises(SystemExit) as cm,
        ):
            with patch.dict(sys.modules):
                sys.modules.pop("noticetrace.__main__", None)
                runpy.run_module("noticetrace.__main__", run_name="__main__")
        self.assertEqual(cm.exception.code, 0)
        self.assertIn(__version__, text.getvalue())

    def test_default_attribution(self):
        with (
            TemporaryDirectory() as d,
            patch(
                "noticetrace.__main__.follow", return_value={"meta": {"query": "original label"}}
            ),
        ):
            path = Path(d) / "result.json"
            main(["follow", "items.txt", "--cache", d, "--out", str(path)])
            self.assertEqual(json.loads(path.read_text())["meta"]["query"], "original label")

    def test_transient_without_retry_header(self):
        url = "https://example.org/unavailable"
        with (
            TemporaryDirectory() as d,
            patch(
                "noticetrace.collect.urlopen",
                side_effect=HTTPError(url, 503, "Please retry", {}, None),
            ) as req,
            patch("noticetrace.collect.time.sleep") as pause,
        ):
            out = collect.get(url, Path(d))
            self.assertEqual(out["status"], 503)
            self.assertEqual(req.call_count, 4)
            self.assertEqual(
                [call.args[0] for call in pause.call_args_list if call.args[0] > 1], [2, 4, 8]
            )

    def test_calendar_rejects_unexpected_record(self):
        n = {
            "pmid": "1",
            "date": "2024-01-06",
            "doi": N,
            "relations": [{"type": "Erratum for", "id": "2", "source": "MED"}],
        }
        with (
            TemporaryDirectory() as d,
            patch("noticetrace.batch.search", side_effect=[[n]] + [[]] * 11 + [[{"pmid": "3"}]]),
            redirect_stderr(io.StringIO()),
        ):
            with self.assertRaisesRegex(RuntimeError, "Unexpected PMID"):
                batch.calendar_sample(2024, 6, 7, d)

    def test_collect_prints_unavailable_status(self):
        n = {"pmid": "1", "date": "2024-01-06", "doi": N, "relations": []}
        errors = io.StringIO()
        with (
            TemporaryDirectory() as d,
            patch("noticetrace.collect.search", return_value=[n]),
            patch(
                "noticetrace.collect.crossref",
                return_value={"status": 404, "time": "2026-12-22T01:00:00Z"},
            ),
            redirect_stderr(errors),
        ):
            out = collect.collect("2024-01-06", "2024-01-07", d)
        self.assertEqual(out["crossref"][N]["status"], 404)
        self.assertIn("status 404", errors.getvalue())


class Diagnostics(Local):
    def test_incompatible_rule_fails(self):
        with patch("noticetrace.evaluate.rule_flags", return_value={"standard": "1"}):
            with self.assertRaisesRegex(ValueError, "Discovery and exact matching disagree"):
                evaluate.evaluate(self.snap, [(A, N)])

    def test_evidence_is_grouped_once(self):
        fields = dict(
            object="article", field="updated-by", entry="3", source="test", raw_type="erratum"
        )
        row = dict(
            _flags="mixed_labels article_status",
            _details=[
                dict(**fields, flag=flag, raw_target=flag + "-target")
                for flag in ("mixed_labels", "article_status")
            ],
        )
        _, info = report._warnings(row)
        self.assertEqual(info.count("mixed_labels-target"), 1)
        self.assertEqual(info.count("article_status-target"), 1)

    def test_blank_lookups_are_not_warnings(self):
        rows = desk.queue(self.snap, desk.sources(self.items))
        r = rows[0].copy()
        r["lookup_notes"] = ""
        self.assertEqual(desk_report._item(r, 0), desk_report._item(dict(r, lookup_notes=" / "), 0))
