"""Make an optional --targets file from the browser output alone.
There is no XML prerequisite. Only explicit "Read original article" links
on DOI-identified pages are exported, regardless of their displayed genre.
"""

import csv
import json
import sys
from pathlib import Path

EX = Path(__file__).resolve().parents[1] / "examples"


def get_rows(tag):
    pages = json.loads((EX / "technical" / (tag + ".json")).read_text(encoding="utf-8"))["rows"]
    ledger = json.loads((EX / tag / "ledger.json").read_text(encoding="utf-8"))
    if len(ledger) != len(pages):
        raise ValueError("Short page ledger")
    for row, w in zip(ledger, pages):
        if w["key"] != row["id"] or w["sha256"] != row["html"]["sha256"]:
            raise ValueError("Unknown page")
        if w.get("identity") != [row["notice"]]:
            continue
        for a in w["original_link"]:
            yield dict(notice_doi=row["notice"], article_doi=a, source_url=row["html"]["final"])


def materialize(tag):
    dest = EX / tag / "buttons.csv"
    with dest.open("x", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=["notice_doi", "article_doi", "source_url"], lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(get_rows(tag))


if __name__ == "__main__":
    for tag in sys.argv[1:]:
        materialize(tag)
