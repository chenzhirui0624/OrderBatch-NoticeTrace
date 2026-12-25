"""Synthetic behaviour tests. Published data are tested separately under validation/."""

import copy
import io
import json
import math
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from tempfile import TemporaryDirectory

from noticetrace import locate as mod
from noticetrace.__main__ import main
from noticetrace.locate_input import restore

EX = Path(__file__).resolve().parents[1] / "examples"
DOI = "10.5555/demo"
Q = [("S", DOI, "River water")]
P = [("S", "a", "Water water stream"), ("S", "b", "Nearby river")]
SNAP = json.loads((EX / "news/follow.json").read_text())
BASE = SNAP["seeds"][0]["article_doi"]


def features():
    return mod.project(Q, P)[0]


class LocateTests(unittest.TestCase):
    def test_title(self):
        self.assertEqual(
            mod.tokens(
                "10.5555/demo https://example.net/x?? www.example.net  <i>Oxygen</i> DOI:10.5555/x"
            ),
            ["oxygen"],
        )
        self.assertEqual(
            mod.terms("ＡＢＣ <b>abc</b> de São sa\u0303o NI １２３ &amp; R2D2"),
            ["123", "abc", "r2d2", "são"],
        )

    def test_score_numeric(self):
        scores, counts = mod.scores(["water"], [("a", 1, [1]), ("b", 3, [2])])
        self.assertAlmostEqual(scores["a"], math.log(1.2) * 2.2 / 1.75, places=11)
        self.assertAlmostEqual(scores["b"], math.log(1.2) * 4.4 / 3.65, places=11)
        self.assertEqual(counts, {"a": 1, "b": 1})

    def test_no_information(self):
        rows = mod.rank(mod.project(Q, [("S", "x", "—"), ("S", "y", "…")])[0])[0]
        self.assertEqual(rows[0]["bm25_state"], "no_overlap")
        for title in ("", "at or", DOI):
            entry = mod.rank(mod.project([("S", DOI, title)], P)[0])[0][0]
            self.assertEqual(entry["overlap_state"], "no_title")
            self.assertEqual(entry["bm25_list"], "")

    def test_order(self):
        self.assertEqual(mod.order({"a": 1.0}, True)[:3], ("single", "a", ["a"]))
        self.assertEqual(mod.order({"a": 5, "b": 3, "c": 3}, True)[:3], ("unique", "a", ["a"]))
        self.assertEqual(mod.order({"b": 4, "a": 4}, True)[:3], ("tie", "", ["a", "b"]))
        self.assertEqual(mod.order({"b": 1, "a": 1, "c": 1}, True)[:3], ("tie", "", []))
        self.assertEqual(mod.order({"a": 4, "b": 0}, True)[:3], ("unique", "a", ["a"]))

    def test_input_order_and_identity(self):
        papers = Q + [("S", "10.5555/other", "Stream")]
        baseline, display = mod.project(papers, P)
        reorder, _ = mod.project(papers[::-1], P[::-1])
        self.assertEqual(baseline, reorder)
        self.assertEqual(mod.rank(baseline), mod.rank(reorder))
        result = mod.rank(baseline)
        self.assertNotEqual(
            mod.material(baseline, display, *result[:3])["identity"],
            mod.material(baseline, {}, *result[:3])["identity"],
        )
        self.assertEqual(len(result[1]), 4)
        self.assertEqual(result[0][0]["overlap_state"], "tie")

    def test_post_rank_join(self):
        ranked = mod.project([("S", BASE.upper(), "Stream")], P)[0]
        decisions, scores, notices, stats = mod.rank(ranked, SNAP)
        self.assertEqual([r["article_doi"] for r in notices], [BASE] * 2)
        self.assertEqual(decisions[0]["notices"], "2")
        self.assertEqual(scores, mod.rank(ranked)[1])
        self.assertEqual(stats["notice_rows"], 2)
        with self.assertRaises(ValueError):
            mod.rank(features(), SNAP)

    def test_repeated_and_unmatched(self):
        for queries, blocks in [
            (Q * 2, P),
            (Q, P + P[:1]),
            (Q, []),
            ([], []),
            (Q, [("G", "A", "text")]),
            (Q, [("S", "x", " ")]),
            (Q, [("S", "!", "text")]),
        ]:
            with self.subTest(q=queries, doc=blocks), self.assertRaises(ValueError):
                mod.project(queries, blocks)

    def test_bad_projection(self):
        data = features()
        source = data["queries"][0]
        one = source["candidates"][0]
        for obj in (
            None,
            {},
            dict(data, queries=[]),
            dict(data, queries=[None]),
            dict(data, queries=[source, source]),
            dict(data, queries=[dict(source, candidates=[None])]),
            dict(data, queries=[dict(source, candidates=[one, one])]),
            dict(data, extra="text"),
        ):
            with self.assertRaises(ValueError):
                restore(obj)
        for replace in (
            {"length": True},
            {"length": 1},
            {"tf": [-2, 0]},
            {"tf": [True, 0]},
            {"tf": [0]},
            {"tf": [22, 1]},
            {"tf": [1, "0"]},
            {"text": "raw"},
        ):
            obj = copy.deepcopy(data)
            obj["queries"][0]["candidates"][0].update(replace)
            with self.assertRaises(ValueError):
                restore(obj)

    def test_inconsistent_counts(self):
        for new_title, new_count, new_len in [
            ("Water", 1, 3),
            ("Mountain", 3, 3),
            ("Mountain", 0, 5),
        ]:
            inputs, _ = mod.project(Q + [("S", "10.5555/other", new_title)], P)
            restore(inputs)
            inputs["queries"][1]["candidates"][0].update(length=new_len, tf=[new_count])
            with self.assertRaises(ValueError):
                restore(inputs)

    def test_csv(self):
        with TemporaryDirectory() as d:
            f = Path(d) / "p.csv"
            for text in ("x,y\nx\n", "x,y\nx,y,z\n", "x,x,y\nx,y,z\n"):
                f.write_text(text)
                with self.assertRaises(ValueError):
                    list(mod.source_rows(f, ("x", "y")))

    def test_command(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            title = root / "test.csv"
            title.write_text("story_id,article_doi,title\nS," + BASE + ",Water\n", encoding="utf-8")
            passage = root / "test2.csv"
            passage.write_text(
                "story_id,passage_id,text\nS,P,water sample </script> localtext\n", encoding="utf-8"
            )
            inputs = ["locate", "--queries", str(title), "--passages", str(passage)]
            main([*inputs, "--include-text", "--out", str(root / "a")])
            path = root / "a/counts.json"
            self.assertNotIn("localtext", path.read_text())
            raw = (root / "a/locate.html").read_text()
            self.assertNotIn("sample </script>", raw)
            self.assertIn("localtext", raw)
            main(
                [
                    "locate",
                    "--counts",
                    str(path),
                    "--snapshot",
                    str(EX / "news/follow.json"),
                    "--out",
                    str(root / "b"),
                ]
            )
            self.assertIn("143903", (root / "b/locate.html").read_text())
            main([*inputs, "--out", str(root / "c")])
            for name in ("b", "c"):
                self.assertNotIn("localtext", (root / name / "locate.html").read_text())
                self.assertEqual(
                    (root / name / "scores.csv").read_bytes(), (root / "a/scores.csv").read_bytes()
                )
            for opts in [inputs, inputs[:-2], ["locate", "--counts", str(path), "--include-text"]]:
                with self.assertRaises(SystemExit), redirect_stderr(io.StringIO()):
                    main([*opts, "--out", str(root / "c")])
