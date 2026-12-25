"""Rebuild the selected communication-journal DOI list from indexed publisher evidence."""

import csv
import json
import sys
from pathlib import Path
from urllib.parse import urlsplit

EX = Path(__file__).resolve().parents[1] / "examples/communication"


def records():
    out = []
    cases = json.loads((EX / "publisher_cases.json").read_text(encoding="utf-8"))
    for e in cases:
        if urlsplit(e["url"]).hostname not in {"academic.oup.com", "www.tandfonline.com"}:
            raise ValueError("Unknown source host")
        for a in e["article_dois"]:
            out.append(
                dict(
                    article_doi=a,
                    notice_doi=e["notice_doi"],
                    journal=e["journal"],
                    case_id=e["case_id"],
                    source_url=e["url"],
                )
            )
    return sorted(out, key=lambda r: (r["article_doi"], r["notice_doi"]))


def write(path):
    out = records()
    with Path(path).open("x", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=out[0], lineterminator="\n")
        w.writeheader()
        w.writerows(out)


if __name__ == "__main__":
    write(sys.argv[1])
