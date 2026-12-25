"""Geometry fixtures cover boundaries, malformed data, and a published example."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from noticetrace import pdf_links as pl
from noticetrace import pdf_review as view
from noticetrace.__main__ import main

FILE = Path(__file__).resolve().parents[1] / "examples/pathways/geometry_74.json"
A = "10.1000/book"
B = "10.2000/item"
N = "10.3000/notice"


def feature(doi, x=1, w=2):
    return dict(doi=doi, box=[x, 1, x + w, 3])


def doc(**kw):
    value = dict(
        file="a.pdf", document_doi=N, status="read", words=[feature(A)], actions=[feature(B)]
    )
    return {**value, **kw}


def data(*docs):
    return dict(schema="noticetrace.pdf.1", documents=list(docs))


class PDFLinks(unittest.TestCase):
    def test_syntax(self):
        for a in (
            A,
            "doi:" + A,
            "https://doi.org/" + A + ".",
            "https://dx.doi.org/10.1000/BOOK,",
            A.upper(),
        ):
            self.assertEqual(pl.printed(a), A)
        for a in ("doi:?foo", "10.1000/", "nope"):
            self.assertFalse(pl.printed(a))
        for a in (A, "http://example.org/" + B, None, "https://doi.org.evil/" + A):
            self.assertFalse(pl.resolver(a))
        self.assertEqual(pl.resolver("https://doi.org/10.1000/%62ook?ref=123"), A)

    def test_boxes(self):
        for v in [
            None,
            [],
            [0, 0, 2],
            [True, 0, 1, 1],
            [0, 0, 2, float("inf")],
            [0, 0, 2, 10**10],
            [1, 0, 1, 1],
            [2, 0, 1, 4],
        ]:
            with self.assertRaises(ValueError):
                pl.compare(data(doc(words=[dict(doi=A, box=v)])))
        for v in [None, {}, dict(doi="HELLO"), dict(doi=A.upper())]:
            with self.assertRaises(ValueError):
                pl.compare(data(doc(actions=[v])))

    def test_bad(self):
        for v in [
            None,
            {},
            data(),
            data(None),
            data(doc(file=None)),
            data(doc(file=" ")),
            data(doc(), doc()),
            data(doc(words=None)),
            data(doc(actions={})),
            data(doc(document_doi="bad")),
            data(doc(status="oops")),
            data(doc(status="unavailable")),
        ]:
            with self.assertRaises(ValueError):
                pl.compare(v)
        with self.assertRaises(ValueError):
            view.report(data(doc()), "unknown")

    def test_boundary_multiple_and_missing(self):
        z = data(
            doc(
                words=[feature(A), feature(B, 4), feature(B, 8), feature(A, 12), feature(N, 1)],
                actions=[
                    feature(B, 2),
                    feature(B, 2),
                    feature(B, 4),
                    feature(A, 9),
                    feature(B, 8),
                    feature(B, 12, 0.9),
                ],
            ),
            doc(file="missing.pdf", words=[], actions=[], status="unavailable"),
        )
        a, b, r, fig = view.report(z)
        self.assertEqual([t["state"] for t in r], ["different", "same", "ambiguous", "unobserved"])
        self.assertEqual(len(fig[0]["overlays"]), 2)
        self.assertEqual(
            (a["assessable_documents"], a["assessable_words"], a["documents_to_check"]), (1, 2, 1)
        )
        self.assertEqual(b[0]["self_words"], "1")
        self.assertEqual(view.report(z, "frontiers")[0]["in_profile"], 0)

    def test_display_escapes_json(self):
        a, b, r, f = view.report(data(doc(file="file</script>.pdf")))
        self.assertNotIn("file</script>", view.render(a, f))

    def test_existing_pdf(self):
        corpus = json.loads(FILE.read_text(encoding="utf8"))
        m, _, _, details = view.report(corpus)
        second, _, _, _ = view.report(corpus, "frontiers")
        self.assertEqual((m["counts"]["different"], second["counts"]["different"]), (5, 1))
        row = next(i for i in details if i["file"] == "M040.pdf")
        self.assertEqual(
            (row["printed"], row["destinations"]),
            ("10.3389/fphar.2021.804000", "10.3389/fphar.2019.00079"),
        )
        self.assertEqual(row["centre_x"], "264.765402")
        self.assertEqual(row["overlays"][0]["box"][0], 221.556)
        with TemporaryDirectory() as tmp:
            dst = Path(tmp) / "capture"
            main(["pdf-links", str(FILE), "--profile", "frontiers", "--out", str(dst)])
            self.assertEqual(json.loads((dst / "summary.json").read_text(encoding="utf-8")), second)
            self.assertIn(row["printed"], (dst / "link_map.html").read_text(encoding="utf-8"))
