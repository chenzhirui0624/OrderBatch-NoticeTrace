"""Small edge cases are synthetic. Two regression tests read the distributed public examples."""

import csv
import json
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from noticetrace import genres, trace, trace_report
from noticetrace.__main__ import main

EX = Path(__file__).resolve().parents[1] / "examples"
NEWS = EX / "news"
SNAP = json.loads((NEWS / "follow.json").read_text(encoding="utf-8"))


def record(q="Q", unit="m", before="5", after="8"):
    return {q: dict(before=before, after=after, unit=unit)}


def match(v="8", units="m", values=None):
    return trace.comparison(dict(quantity="Q", unit=units, value=v), values)[0]


class TraceTests(unittest.TestCase):
    def test_decimal_not_float(self):
        self.assertEqual(
            match(
                "9007199254740993",
                values=record(before="9007199254740992", after="9007199254740993"),
            ),
            "revised",
        )
        self.assertEqual(match("0.0030", values=record(before="0.003")), "prior")
        self.assertEqual(match("-0", values=record(before="+0.00", after="0")), "stable")
        self.assertEqual(match("0.3", values=record(before="0.33")), "other_value")

    def test_do_not_infer(self):
        self.assertEqual(match(), "unassessed")
        self.assertEqual(match(values=record("q")), "other_quantity")
        self.assertEqual(match(units="cm", values=record()), "unit_mismatch")

    def test_reject_non_decimals(self):
        for v in (" 1", "=1+1", "NaN", "inf", "1,000", "1e12", "1/2", ".", "1" * 101):
            with self.subTest(v=v), self.assertRaises(ValueError):
                trace.number(v)

    def test_time(self):
        d = "2024-02-29"
        rec = dict(publisher_date=d, med_date="", date_state="after")
        for when, expected in [
            ("", ("unknown", "")),
            ("2024-02-28", ("later_notice", "-1")),
            ("2024-03-01", ("earlier_notice", "1")),
            (d, ("same_day", "0")),
        ]:
            self.assertEqual(trace.timeline(rec, when), expected)
        self.assertEqual(
            trace.timeline(dict(rec, med_date="2024-02-28", date_state="conflict"), d),
            ("conflict", ""),
        )
        self.assertEqual(trace.timeline(dict(rec, publisher_date=""), d), ("unknown", ""))

    def test_public_rows(self):
        result = trace.compare_values(
            SNAP, NEWS / "items.csv", NEWS / "events.csv", NEWS / "values.csv"
        )
        self.assertEqual(
            [(r["item_id"], r["match"], r["edition_minus_notice_days"]) for r in result],
            [
                ("L01", "revised", "4"),
                ("L01", "other_quantity", "-196"),
                ("L02", "other_quantity", "4"),
                ("L02", "prior", "-196"),
            ],
        )

    def test_climate(self):
        ed = json.loads((EX / "editorial/follow.json").read_text())
        rows = trace.compare_values(
            ed, NEWS / "climate_items.csv", NEWS / "climate_events.csv", NEWS / "climate_values.csv"
        )
        self.assertEqual(
            [(r["value"], r["match"], r["edition_minus_notice_days"]) for r in rows],
            [("4.0", "stable", "-32"), ("6.5", "stable", "-32")],
        )

    def test_file_errors(self):
        with TemporaryDirectory() as folder:
            items = Path(folder) / "items"
            updates = Path(folder) / "updates"
            a = (NEWS / "items.csv").read_text()
            b = (NEWS / "values.csv").read_text()
            for x, y in [
                (a.replace("2024-12-19", "2024-10-16"), b),
                (a, b.replace("143903", "143901")),
                (a, b + b.splitlines(True)[1]),
                (a, b.replace("42000", "x")),
                (a.replace("34700", "9e-1"), b),
            ]:
                items.write_text(x)
                updates.write_text(y)
                with self.assertRaises(ValueError):
                    trace.compare_values(SNAP, items, None, updates)
            items.write_text(a)
            updates.write_text(b.splitlines(True)[0])
            self.assertEqual(
                {r["match"] for r in trace.compare_values(SNAP, items, None, updates)},
                {"unassessed"},
            )

    def test_inert_payload(self):
        page = trace_report.render(
            [dict(locator="</script><script>alert(1)</script> &")], dict(identity="demo")
        )
        self.assertNotIn("<script>alert(1)", page)
        self.assertIn(r"\u003c/script", page)

    def test_entry(self):
        with TemporaryDirectory() as folder, redirect_stdout(StringIO()):
            out = Path(folder) / "trace"
            main(
                [
                    "trace",
                    *map(str, [NEWS / "follow.json", NEWS / "items.csv", NEWS / "values.csv"]),
                    "--events",
                    str(NEWS / "events.csv"),
                    "--out",
                    str(out),
                ]
            )
            self.assertTrue((out / "trace.html").is_file())
            with (out / "comparisons.csv").open(encoding="utf-8-sig", newline="") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 4)
            self.assertEqual(rows[-1]["edition_minus_notice_days"], "-196")


def doc(
    genre="correction",
    title="<italic>Correction</italic> to A",
    subject="",
    relation="corrected-article",
    target="10.9999/a",
):
    return (
        '<article xmlns:xlink="http://www.w3.org/1999/xlink" article-type="'
        + genre
        + '"><front><article-meta><article-id pub-id-type="doi">10.9999/b</article-id><title-group><article-title>'
        + title
        + "</article-title></title-group><article-categories><subj-group><subject>"
        + subject
        + '</subject></subj-group></article-categories><related-article related-article-type="'
        + relation
        + '" xlink:href="'
        + target
        + '"/></article-meta></front></article>'
    ).encode()


class GenreTests(unittest.TestCase):
    def test_bad(self):
        for raw in [b"bad", b"<!ENTITY a>"]:
            self.assertEqual(genres.examine(raw)["flag"], "unreadable")
        self.assertEqual(genres.examine(b"<book/>")["flag"], "outside_profile")

    def test_untyped(self):
        r = genres.examine(doc("other", relation="reviewed-article"))
        self.assertEqual(r["flag"], "label_without_typed_pair")
        self.assertEqual(r["typed_pairs"], "0")
        self.assertEqual(r["related_dois"], "10.9999/a")

    def test_commentary(self):
        r = genres.examine(doc(title="Commentary: example"))
        self.assertEqual(r["flag"], "other_genre")
        self.assertEqual(r["typed_pairs"], "1")
        self.assertEqual(genres.examine(doc(subject="General Commentary"))["flag"], "other_genre")

    def test_other_cases(self):
        self.assertEqual(genres.examine(doc())["flag"], "no_rule_trigger")
        self.assertEqual(genres.examine(doc(title="", target=""))["flag"], "incomplete_pair")
        self.assertEqual(genres.examine(doc(title=""))["flag"], "no_label")
        self.assertEqual(
            genres.examine(b"<article><front><article-meta/></front></article>")["document_doi"], ""
        )

    def test_local_folder(self):
        with TemporaryDirectory() as folder:
            p = Path(folder) / "example.xml"
            p.write_bytes(doc())
            r = genres.ledger(p.parent, [{"file": "example.xml"}])
            self.assertEqual(r[0]["title"], "Correction to A")
