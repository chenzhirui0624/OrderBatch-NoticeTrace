"""Retain only article ID, link code and public story metadata from the manual file.

Fleerackers et al., 2022. Harvard Dataverse 10.7910/DVN/WNDOFL v2.1, CC0.
No news excerpts, free text, personal responses or Altmetric files are needed.
"""

import argparse
import csv
import io
from datetime import datetime
from hashlib import sha256
from pathlib import Path

DIGEST = "9e81f0a9ab8fe9c0c269a4ec90caa57c698200db55c95ccfb0593a64736ac843"
TAB = "d8c6e5c1db29eb3e5a655c19400320677e5e2beb885879f25262e8d2e18dcd9f"
BASE = Path(__file__).resolve().parents[1] / "examples" / "mentions"


def require(value, message):
    if not value:
        raise ValueError(message)


def content(path, delimiter=","):
    data = path.read_bytes()
    require(
        sha256(data).hexdigest() == (DIGEST if delimiter == "," else TAB),
        "Expected unmodified manual dataset 6050037, Harvard Dataverse V2.1",
    )
    f = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""), delimiter=delimiter)
    fields = (
        "gold_id",
        "URL",
        "identifier",
        "ResearchMentioned",
        "HasLink",
        "outlet",
        "mention_date",
    )
    require(set(fields) <= set(f.fieldnames or []), "Source columns missing")
    return [tuple(r[k] for k in fields) for r in f]


def project(source, tab=None):
    raw = content(source)
    if tab:
        require(raw == content(tab, "\t"), "Coding fields differ between file formats")
    require(
        len(raw) == 674 and {int(t[0]) for t in raw} == set(range(674)), "Source IDs have changed"
    )
    output = io.StringIO(newline="")
    w = csv.writer(output, lineterminator="\n")
    w.writerow(["item_id", "item_url", "identifier", "mentioned", "linked", "outlet", "published"])
    for i, url, identifier, mentioned, linked, outlet, when in raw:
        date = datetime.strptime(when, "%Y-%m-%d %H:%M:%S").date().isoformat()
        w.writerow([f"F{int(i):03}", url, identifier, mentioned, linked, outlet, date])
    return output.getvalue().encode("utf-8")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path, help="Original content_analysis_dataset.csv")
    p.add_argument("--tab", type=Path, help="Optional Dataverse TAB export of the same file")
    p.add_argument(
        "--out", type=Path, help="New CSV path, otherwise compare the supplied projection"
    )
    args = p.parse_args()
    body = project(args.source, args.tab)
    if args.out:
        with args.out.open("xb") as fp:
            fp.write(body)
    else:
        require(body == (BASE / "coded.csv").read_bytes(), "Stored projection differs")
    print("Verified 674 input rows and seven fields.", sha256(body).hexdigest())
