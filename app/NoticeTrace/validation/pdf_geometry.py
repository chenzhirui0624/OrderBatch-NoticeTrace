"""Collect text-free geometry for two disjoint samples. No URI actions are opened."""

import argparse
import sys
from pathlib import Path

from frontiers_collect import get_file
from pathways_input import GROUPS, OUT, dump
from pdf_collect import CASES, FILE
from verify_v4 import EX, read, require


def selection(first):
    for folder in GROUPS:
        for row in read(EX / folder / "ledger.json"):
            if (folder == "repeated" or row["id"] in CASES) == first:
                yield dict(
                    id=row["id"],
                    doi=row["notice"],
                    journal=row.get("journal", "communication"),
                    frame=folder,
                )


def fetch(cache, poppler, first):
    sys.path.insert(0, str(EX.parent / "tools"))
    from project_pdf import build, empty, project

    earlier = {x["id"]: x for x in read(FILE)["rows"]}
    rows = []
    groups = list(selection(first))
    require(len(groups) == (74 if first else 334), "Wrong number of documents")
    for x in groups:
        attempts = []
        n = x["doi"]
        for count in range(3):
            place = cache if not count else cache / ("retry" + str(count))
            place.mkdir(exist_ok=True, parents=True)
            log, raw = get_file(n, "pdf", place, x["journal"])
            attempts.append(log)
            if log["status"] not in (0, 408, 429, 500, 502, 503, 504):
                break
        if first:
            prior = earlier[x["id"]]
            require(prior["previous"] + [prior["receipt"]] == attempts, "Different PDF history")
        fname = x["id"] + ".pdf"
        data = (
            project(raw, fname, n, poppler)
            if log["status"] == 200
            else empty(fname, n, "unavailable")
        )
        rows.append(dict(**data, frame=x["frame"], receipts=attempts))
        print(fname, log["status"], data["status"], flush=True)
    return build(rows, poppler)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("cache", type=Path)
    p.add_argument("--pdftotext", default="pdftotext")
    p.add_argument("--motivating", action="store_true")
    args = p.parse_args()
    path = OUT / ("geometry_74.json" if args.motivating else "geometry_334.json")
    data = fetch(args.cache, args.pdftotext, args.motivating)
    if path.exists():
        require(data == read(path), "Projected coordinates changed")
    else:
        dump(path, data)
