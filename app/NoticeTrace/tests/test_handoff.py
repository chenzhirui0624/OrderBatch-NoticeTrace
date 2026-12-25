"""Verify separation of observation forms, worklists and reference frames."""

import contextlib
import csv
import io
import json
import tempfile
import unittest
from pathlib import Path

from noticetrace.__main__ import main
from noticetrace.collect import read_pairs
from noticetrace.desk import queue, sources
from noticetrace.handoff import prepare
from noticetrace.leads import annotate, screen

T = Path(__file__).resolve().parents[1] / "examples/titles"


class HandoffTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = annotate(screen(T / "catalogue.csv")[0], T / "inspection.csv")
        cls.snap = json.loads((T / "follow.json").read_text(encoding="utf-8"))

    def test_only_reviewed_links(self):
        forms, links = prepare(self.rows, T / "checklist.csv")
        self.assertEqual(len(forms), 72)
        self.assertEqual([r["case_id"] for r in links], ["T018"])
        self.assertTrue(all("assessment" not in f for f in forms))
        self.assertTrue(all(x not in links[0] for x in ("event_date", "notice_date")))
        self.assertIn("2026-12-22", links[0]["change_note"])

    def test_raw_inspections_not_evidence(self):
        with self.assertRaisesRegex(ValueError, "Raw inspections"):
            queue(self.snap, sources(T / "checklist.csv"), T / "inspection.csv")
        with self.assertRaisesRegex(ValueError, "assessments"):
            read_pairs(T / "inspection.csv")

    def test_requires_inspection(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            contextlib.redirect_stderr(io.StringIO()),
            self.assertRaises(SystemExit),
        ):
            main(
                [
                    "leads",
                    str(T / "catalogue.csv"),
                    "--for-desk",
                    str(T / "checklist.csv"),
                    "--out",
                    tmp + "/out",
                ]
            )

    def test_unsupported_excluded_and_dates_checked(self):
        row = next(r for r in self.rows if r["case_id"] == "T018")
        for status in ["", "uncertain", "unavailable", "contradicted"]:
            self.assertFalse(prepare([dict(row, assessment=status)], T / "checklist.csv")[1])
        with self.assertRaises(ValueError):
            prepare([dict(row, checked_utc="2026-11-31")], T / "checklist.csv")

    def test_three_pathways(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            out = Path(tmp) / "review"
            main(
                [
                    "leads",
                    str(T / "catalogue.csv"),
                    "--for-desk",
                    str(T / "checklist.csv"),
                    "--inspection",
                    str(T / "inspection.csv"),
                    "--snapshot",
                    str(T / "follow.json"),
                    "--out",
                    str(out),
                ]
            )
            self.assertEqual(
                (out / "proposed_origins.txt").read_bytes(), (T / "origins.txt").read_bytes()
            )
            with (out / "inspection_blank.csv").open(encoding="utf-8-sig", newline="") as f:
                pending = list(csv.DictReader(f))
            self.assertEqual(len(pending), 72)
            self.assertTrue(all(not r["assessment"] and not r["method"] for r in pending))
            results = queue(self.snap, sources(T / "checklist.csv"), out / "events.csv")
            self.assertEqual(
                {r["item_id"]: r["evidence"] for r in results},
                {"T018": "local", "T086": "index", "T007": "none"},
            )
