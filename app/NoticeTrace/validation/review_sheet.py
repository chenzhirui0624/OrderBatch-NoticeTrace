"""Produce a blinded blank worksheet of publisher-page checks for a future human review."""

import csv
import json
import sys
from hashlib import sha256
from pathlib import Path
from urllib.parse import quote

from noticetrace.audit import audit
from noticetrace.review import REQUIRED

ROOT = Path(__file__).resolve().parents[1]


def rank(r, seed):
    return sha256((seed + r["article_doi"] + "\t" + r["notice_doi"]).encode()).digest()


def make(dest):
    data = json.loads((ROOT / "examples/may2024.json").read_text(encoding="utf-8"))
    rows = audit(data)[0]
    todo = [r for r in rows if r["pair_class"] == "neither"]
    controls = sorted(
        [r for r in rows if r["pair_class"] == "both"], key=lambda r: rank(r, "reference")
    )[: len(todo)]
    with Path(dest).open("x", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(
            f, fieldnames=[*REQUIRED, "subject_zh", "a_evidence_zh", "n_evidence_zh"]
        )
        w.writeheader()
        for i, row in enumerate(sorted(todo + controls, key=lambda r: rank(r, "review")), 1):
            w.writerow(
                {
                    "id": f"P{i:02d}",
                    "article_doi": row["article_doi"],
                    "notice_doi": row["notice_doi"],
                    "a_url": "https://doi.org/" + quote(row["article_doi"], safe="/"),
                    "n_url": "https://doi.org/" + quote(row["notice_doi"], safe="/"),
                }
            )


if __name__ == "__main__":
    make(sys.argv[1] if len(sys.argv) > 1 else "review.csv")
