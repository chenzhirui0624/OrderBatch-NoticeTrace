"""Two-centre decisions distinguish string identity from layout and action scope."""

import csv
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from noticetrace.__main__ import main
from noticetrace.pdf_review import report

EX = Path(__file__).resolve().parents[1] / "examples/pathways"
p = "10.3389/fabc"
article = p + ".2021.555"
notice = p + ".2021.666"
digest = "9" * 64


def record(**kw):
    return dict(
        dict(
            file="one",
            word=1,
            prefix=p + ".",
            continuation="2021.555",
            sha256=digest,
            box=[2, 4, 5, 6],
        ),
        **kw,
    )


def parts(*rows):
    return dict(schema="noticetrace.lines.1", files=1, records=list(rows))


def sample(first=article, second=article, own=notice, display=p):
    boxes = ([8, 1, 13, 3], [2, 4, 5, 6])
    acts = [dict(doi=d, box=b) for d, b in zip((first, second), boxes) if d]
    doc = dict(
        file="one",
        document_doi=own,
        sha256=digest,
        status="read",
        words=[dict(doi=display, box=boxes[0])],
        actions=acts,
    )
    return dict(schema="noticetrace.pdf.1", documents=[doc])


class Layout(unittest.TestCase):
    def test_join_criteria(self):
        for a, b, expected in [
            (article, article, "same"),
            (notice, notice, "different"),
            (article, notice, "ambiguous"),
            (None, None, "unobserved"),
            (None, notice, "unobserved"),
            (article, None, "unobserved"),
        ]:
            data = sample(a, b)
            m, files, rows, d = report(data, "frontiers", parts(record()))
            self.assertEqual(rows[0]["state"], expected)
            self.assertEqual(m["counts"], {expected: 1})
            self.assertEqual(len(d[0]["next_piece"]["overlays"]), int(bool(b)))
            self.assertEqual(files[0][expected], "1")
            self.assertEqual(
                files[0]["conflict_in_profile"], "yes" if expected == "different" else "no"
            )
            self.assertEqual(data["documents"][0]["words"][0]["doi"], p)

    def test_scope(self):
        m, files, rows, _ = report(sample(own=article), "all", parts(record()))
        self.assertEqual(m["non_self"], 0)
        self.assertEqual(files[0]["self_words"], "1")
        self.assertEqual(rows, [])
        for b in [[9, 5, 10, 6], [1, 1, 2, 3], [2, 8, 6, 10]]:
            m, _, rows, _ = report(sample(), "frontiers", parts(record(box=b)))
            self.assertEqual(m["layout"], {"rejected": 1})
            self.assertEqual(rows[0]["in_profile"], "no")
        self.assertEqual(report(sample(), "all", parts())[0]["layout"], {"single": 1})

    def test_corruption(self):
        for item in [
            {},
            [],
            dict(schema="noticetrace.lines.1", files=1),
            parts(None),
            parts(record(file="no")),
            parts(record(), record()),
            parts(record(word=True)),
            parts(record(word=0)),
            parts(record(sha256="8" * 64)),
            parts(record(sha256="")),
            parts(record(prefix="unexpected")),
            parts(record(continuation="2021.anything")),
            parts(record(box=[1, 1, 0, 1])),
            parts(record(continuation=None)),
        ]:
            with self.assertRaises(ValueError):
                report(sample(), "all", item)
        with self.assertRaises(ValueError):
            report(sample(own=p), "all", parts(record()))
        other = "10.3322/fr"
        with self.assertRaises(ValueError):
            report(sample(display=other), "all", parts(record(prefix=other + ".")))

    def test_edition(self):
        with TemporaryDirectory() as root:
            dest = Path(root) / "out"
            main(
                [
                    "pdf-links",
                    str(EX / "geometry_334.json"),
                    "--continuations",
                    str(EX / "lines_334.json"),
                    "--profile",
                    "frontiers",
                    "--out",
                    str(dest),
                ]
            )
            m = json.loads((dest / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(m["assessable_words"], 310)
            with (dest / "words.csv").open(encoding="utf-8-sig") as fp:
                joined = [r for r in csv.DictReader(fp) if r["layout"] == "joined"]
            self.assertEqual([r["state"] for r in joined], ["different", "same"])
            self.assertEqual(joined[0]["first_actions"], joined[0]["document_doi"])
            self.assertEqual(joined[0]["second_actions"], joined[0]["document_doi"])
