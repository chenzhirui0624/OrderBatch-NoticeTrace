"""Test acquisition with synthetic HTTP responses and no network connections."""

import csv
import io
import json
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from noticetrace import collect
from noticetrace.__main__ import main
from noticetrace.anchors import scan
from noticetrace.audit import audit
from noticetrace.review import REQUIRED

A = "10.9999/a"
N = "10.9999/b"
STAMP = "2026-01-01T13:10:00+00:00"
URL = "https://example.org/demo"


class Reply(io.BytesIO):
    status = 200

    def __init__(self, payload):
        super().__init__(json.dumps(payload).encode())


def meditem(i, **fields):
    return {"source": "MED", "pmid": str(i), "firstPublicationDate": "2024-01-06", **fields}


def page(*records, total=None, cursor=None):
    return Reply(
        {
            "hitCount": len(records) if total is None else total,
            "resultList": {"result": list(records)},
            "nextCursorMark": cursor,
        }
    )


def responses():
    article = meditem(
        1,
        doi=A,
        commentCorrectionList={
            "commentCorrection": [{"type": "Erratum in", "id": "2", "source": "MED"}]
        },
    )
    notice = meditem(
        2,
        doi=N,
        commentCorrectionList={
            "commentCorrection": [{"type": "Erratum for", "id": "1", "source": "MED"}]
        },
    )
    return [
        page(notice),
        page(article),
        Reply(
            {
                "message": {
                    "DOI": A,
                    "updated-by": [{"type": "erratum", "DOI": N, "source": "publisher"}],
                }
            }
        ),
        Reply({"message": {"DOI": N, "update-to": [{"type": "erratum", "DOI": A}]}}),
    ]


class Acquisition(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for attr, target in (
            ("get", "noticetrace.collect.urlopen"),
            ("sleep", "noticetrace.collect.time.sleep"),
        ):
            p = patch(target)
            setattr(self, attr, p.start())
            self.addCleanup(p.stop)
        self.get.side_effect = AssertionError("Unexpected call")

    def run_cli(self, *args):
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            main(list(map(str, args)))

    def test_cache_replay_and_key_integrity(self):
        self.get.side_effect = [Reply({"data": "test"})]
        initial = collect.get(URL, self.root)
        self.assertEqual(collect.get(URL, self.root), initial)
        self.get.assert_called_once()
        f = next(self.root.glob("*.json"))
        f.write_text(json.dumps(dict(initial, url="https://example.org/wrong")))
        with self.assertRaises(ValueError):
            collect.get(URL, self.root)

    def test_backoff_after_throttling(self):
        self.get.side_effect = [
            HTTPError(URL, 429, "limited", {"Retry-After": "7"}, None),
            Reply({"x": 1}),
        ]
        self.assertEqual(collect.get(URL, self.root)["status"], 200)
        self.sleep.assert_any_call(7)

    def test_terminal_http_failure(self):
        self.get.side_effect = HTTPError(URL, 404, "unknown DOI", {}, None)
        self.assertEqual(collect.get(URL, self.root)["status"], 404)
        self.get.assert_called_once()
        self.assertEqual(list(self.root.iterdir()), [])

    def test_invalid_json_and_network_errors(self):
        malformed = io.BytesIO(b"bad JSON")
        malformed.status = 200
        self.get.side_effect = [malformed, URLError("no network"), TimeoutError(), OSError()]
        self.assertEqual(collect.get(URL, self.root)["status"], 0)
        self.assertEqual(self.get.call_count, 4)

    def test_pagination(self):
        self.get.side_effect = [page(meditem(1), total=2, cursor="next"), page(meditem(2), total=2)]
        log = []
        self.assertEqual([r["pmid"] for r in collect.search("text", self.root, log)], ["1", "2"])
        self.assertEqual(len(log), 2)

    def test_pagination_invariants(self):
        for i, items in enumerate(
            [
                [page(meditem(1), total=2, cursor="*")],
                [page(meditem(1), total=2, cursor="ok"), page(meditem(1), total=2)],
                [page(meditem(1), total=2, cursor="ok"), page(meditem(2), total=3)],
                [page(meditem("non-numeric"))],
                [page(meditem(2, source="PPR"))],
            ]
        ):
            self.get.side_effect = items
            with self.assertRaises((ValueError, RuntimeError)):
                list(collect.search("test" + str(i), self.root, []))

    def test_cli_full_sample_round_trip(self):
        self.get.side_effect = responses()
        full = self.root / "capture.json"
        self.run_cli("collect", "2024-01-06", "2024-01-07", "--cache", self.root, "--out", full)
        snap = json.loads(full.read_text())
        self.assertEqual(audit(snap)[0][0]["pair_class"], "both")
        self.run_cli("diff", full, full, "--out", self.root / "diff.json")
        self.assertEqual(json.loads((self.root / "diff.json").read_text()), [])
        with self.assertRaises(SystemExit):
            self.run_cli("diff", full, full, "--out", full)
        self.run_cli("audit", full, "--out", self.root / "report")
        review = self.root / "checks.csv"
        with review.open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=REQUIRED)
            writer.writeheader()
            writer.writerow(
                dict(
                    id="P1",
                    article_doi=A,
                    notice_doi=N,
                    a_code="unknown",
                    n_code="unknown",
                    a_url=URL,
                    n_url=URL + "/b",
                    a_evidence="Unreachable",
                    n_evidence="Unreachable",
                    subject="Unknown",
                    subject_url=URL,
                    checked_utc=STAMP,
                    coder="Synthetic",
                )
            )
        self.run_cli("review", full, review, "--out", self.root / "review")
        self.assertTrue((self.root / "review/review.html").exists())
        xml = self.root / "refs.json"
        xml.write_text(json.dumps({"records": {"1": {}, "2": {}}}))
        self.run_cli("reconcile", full, xml, "--out", self.root / "hints.csv")
        self.assertEqual(len((self.root / "hints.csv").read_text().splitlines()), 1)

    def test_collect_date_bounds(self):
        with self.assertRaises(ValueError):
            collect.collect("2024-01-07", "2024-01-06", self.root)
        self.get.side_effect = responses()
        with self.assertRaises(RuntimeError):
            collect.collect("2024-02-06", "2024-02-07", self.root)

    def test_unexpected_target(self):
        r = responses()
        r[1] = page(meditem(3, doi=A))
        self.get.side_effect = r
        with redirect_stderr(io.StringIO()), self.assertRaises(RuntimeError):
            collect.collect("2024-01-06", "2024-01-07", self.root)

    def test_imported_pairs_projection(self):
        src = self.root / "pairs.csv"
        src.write_text(f"article_doi,notice_doi,private\n{A},{N},UnpublishedText\n")
        self.get.side_effect = [
            page(meditem(1, doi=A), meditem(2, doi=N), meditem(3, doi="10.9999/c")),
            Reply({"message": {"DOI": A, "updated-by": [None]}}),
            HTTPError(URL, 404, "unknown", {}, None),
        ]
        self.run_cli("pairs", src, "--cache", self.root, "--out", self.root / "capture.json")
        snapshot = json.loads((self.root / "capture.json").read_text())
        self.assertEqual(set(snapshot["med"]), {"1", "2"})
        self.assertEqual(audit(snapshot)[0][0]["pair_class"], "unassessable")
        for args in self.get.call_args_list:
            self.assertNotIn("UnpublishedText", args[0][0].full_url)

    def test_relative_base(self):
        h = b'<base href="/journals/"><a href="fix">see update</a>'
        self.assertEqual(len(scan(h, URL, A, "https://example.org/journals/fix")["hits"]), 1)
