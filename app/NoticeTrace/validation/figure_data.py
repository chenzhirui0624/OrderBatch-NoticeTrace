"""Recalculate the mutually exclusive retrieval counts for Figure 3 offline."""

import csv
import sys

from verify_v3 import inspect_sample

if __name__ == "__main__":
    frames = []
    for folder in ("calendar_discovery", "publisher", "communication"):
        stats, _ = inspect_sample(folder)
        if stats["reference_pairs"] != sum(stats["routes"].values()):
            raise ValueError("Missing route assessment")
        frames.append(stats["routes"])
    with open(sys.argv[1], "x", encoding="utf-8", newline="") as out:
        w = csv.writer(out, lineterminator="\n")
        w.writerow(["route", "Calendar", "Publisher XML", "Communication"])
        for k in ("MED", "Crossref", "Crossref+MED", "neither"):
            w.writerow([k, *(r.get(k, 0) for r in frames)])
