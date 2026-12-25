"""Project the 2024 notice-based pairs into two separate files, hiding notices from follow."""

import csv
import json
import sys
from pathlib import Path


def compute(snapshot):
    pairs = set()
    for row in snapshot["notices"].values():
        n = row["doi"].strip().lower()
        for rel in row["relations"]:
            if rel["type"] == "Erratum for" and rel["source"] == "MED" and str(rel["id"]).isdigit():
                a = snapshot["articles"][str(rel["id"])]["doi"].strip().lower()
                if not n or not a:
                    raise ValueError("The calendar test expects two DOI identifiers")
                pairs.add((a, n))
    return sorted(pairs)


if __name__ == "__main__":
    path = Path(sys.argv[1])
    pairs = compute(
        json.loads(
            (Path(__file__).resolve().parents[1] / "examples/calendar2024.json").read_text(
                encoding="utf-8"
            )
        )
    )
    path.mkdir(exist_ok=True, parents=True)
    with (path / "reference.csv").open("x", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["article_doi", "notice_doi"])
        w.writerows(pairs)
    with (path / "origins.txt").open("x", encoding="utf-8") as f:
        f.writelines(a + "\n" for a in sorted({a for a, n in pairs}))
