"""Audit the two-piece sensitivity check, including a same-point PDFKit reading."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from reader_points import EX, documents, observations

from noticetrace.pdf_links import resolver
from noticetrace.pdf_review import report

OUT = Path(__file__).with_name("line_totals.json")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def run():
    hits = read(EX / "reader.json")
    recorded = list(observations())
    assert len(hits) == len(recorded)
    comparisons = []
    for (group, d, i, part, (x, y, u, v)), h in zip(recorded, hits):
        assert (d["file"], i, part) == (h["file"], h["index"], h["segment"])
        assert (h["status"] == "none" and h["uri"] == "") or (
            h["status"] == "url" and resolver(h["uri"])
        )
        actual = resolver(h["uri"])
        projected = set()
        for a in d["actions"]:
            left, top, right, bottom = a["box"]
            if left <= (x + u) / 2 <= right and top <= (y + v) / 2 <= bottom:
                projected.add(a["doi"])
        claim = " | ".join(sorted(projected))
        comparisons.append(
            dict(
                group=group,
                file=h["file"],
                word=i,
                part=part,
                projected=claim,
                pdfkit=actual,
                result="equal"
                if actual == claim and actual
                else "both_empty"
                if actual == claim
                else "unequal",
            )
        )
    result = {}
    for group in (74, 334):
        data = documents(group)
        meta, _, rows, _ = report(data, "frontiers", read(EX / f"lines_{group}.json"))
        checked = [r for r in comparisons if r["group"] == group]
        matched = [r for r in rows if r["layout"] == "joined"]
        result[str(group)] = dict(
            joined=meta,
            joined_only=dict(Counter(r["state"] for r in matched)),
            flagged=[
                r["file"] for r in rows if r["in_profile"] == "yes" and r["state"] == "different"
            ],
            points=len(checked),
            reader=dict(Counter(r["result"] for r in checked)),
        )
    return result, comparisons


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=Path)
    args = parser.parse_args()
    result, comparisons = run()
    assert result == read(OUT)
    if args.rows:
        with args.rows.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(comparisons[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(comparisons)
    print(json.dumps(result, sort_keys=True))
