"""Browser data entry handoff. Only the climate example is an observed case."""

import csv
import json
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from noticetrace import entry, trace
from noticetrace.__main__ import main, table

ROOT = Path(__file__).resolve().parents[1] / "examples"
EXAMPLE = ROOT / "news/form.json"


def sample():
    return json.loads(EXAMPLE.read_text(encoding="utf-8"))


class EntryTests(unittest.TestCase):
    def test_cli_form_and_roundtrip(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "case.html"
            out = Path(tmp) / "input"
            main(["form", "--example", str(EXAMPLE), "--out", str(path)])
            self.assertIn("Muser Press", path.read_text(encoding="utf-8"))
            self.assertNotIn("Muser Press", entry.render())
            main(["inputs", str(EXAMPLE), "--out", str(out)])
            original = sample()
            self.assertEqual(
                (out / "origins.txt").read_text().strip(), original["story"]["article_doi"]
            )
            result = trace.compare_values(
                json.loads((ROOT / "editorial/follow.json").read_text(encoding="utf-8")),
                out / "items.csv",
                out / "events.csv",
                out / "values.csv",
            )
            self.assertEqual(len(result), 2)
            self.assertEqual(
                {(r["match"], r["edition_minus_notice_days"]) for r in result}, {("stable", "-32")}
            )
            with self.assertRaises(FileExistsError):
                entry.convert(original, out)

    def test_multiple_notices_and_missing_comparisons(self):
        x = sample()
        x["notices"].append(
            {
                **deepcopy(x["notices"][0]),
                "values": [],
                "notice_doi": "https://doi.org/10.9999/Other",
            }
        )
        a, b, c = entry.unpack(x)
        self.assertEqual((len(a), len(b), len(c)), (2, 2, 2))
        self.assertEqual(b[-1]["notice_doi"], "10.9999/other")

    def test_wrong_shape(self):
        for z in [
            {},
            {**sample(), "format": "other"},
            {**sample(), "passages": []},
            {**sample(), "notices": [{}]},
            {**sample(), "notices": [sample()["notices"][0]] * 101},
        ]:
            with self.assertRaises(ValueError):
                entry.unpack(z)

    def test_invalid_fields(self):
        for k, v in [
            ("outlet", None),
            ("outlet", ""),
            ("outlet", "@eval"),
            ("outlet", "a\nb"),
            ("outlet", "x" * 2001),
            ("item_url", "file:///tmp/notes"),
            ("edition", "2020-01-01"),
            ("published", "2024-02-30"),
            ("article_doi", "10.9999/无"),
            ("article_doi", "10.1234/n\x7f"),
        ]:
            d = sample()
            d["story"][k] = v
            with self.subTest(key=k), self.assertRaises(ValueError):
                entry.unpack(d)
        for z in ["+0.00", "3e-1", "1,000"]:
            d = sample()
            d["passages"][0]["value"] = z
            with self.assertRaises(ValueError):
                entry.unpack(d)

    def test_identity_checks(self):
        for mode in ["duplicate", "self", "key"]:
            d = sample()
            n = d["notices"][0]
            if mode == "duplicate":
                d["notices"].append(n)
            if mode == "self":
                n["notice_doi"] = d["story"]["article_doi"]
            if mode == "key":
                n["values"].append(n["values"][0])
            with self.assertRaises(ValueError):
                entry.unpack(d)

    def test_bounded_input_precedes_writes(self):
        d = sample()
        d["notices"][0]["values"][-1]["unit"] = ""
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            with self.assertRaises(ValueError):
                entry.convert(d, out)
            self.assertFalse(out.exists())

    def test_escaping_and_numeric_outputs(self):
        d = sample()
        d["story"]["outlet"] = 'See </script><em>data</em> & "context"'
        self.assertNotIn("<em>data</em>", entry.render(d))
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "out.csv"
            table(
                path,
                [dict(value="-0.03", before="+0.20", after="-0+1", note="=1+1")],
                ["value", "before", "after", "note"],
            )
            with path.open(encoding="utf-8-sig") as f:
                self.assertEqual(
                    next(csv.DictReader(f)),
                    dict(value="-0.03", before="+0.20", after="'-0+1", note="'=1+1"),
                )
