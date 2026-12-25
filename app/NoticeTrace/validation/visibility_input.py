"""Project the published visibility variables from Hepkema (2026), CC BY 4.0."""

import csv
import io
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

from external_sample import DIGEST

from noticetrace.collect import doi

OUT = Path(__file__).resolve().parents[1] / "examples/visibility"
CREDIT = "W. Hepkema, 2026, https://doi.org/10.5281/zenodo.21133475, CC BY 4.0. Adapted identifiers and publisher visibility variables."
MULTI = {"yes, two", "yes, three", "yes, multiple"}


def prepare(path, dest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Source CSV checksum differs")
    rd = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")), delimiter=";")
    projected = []
    for r in rd:
        a, n = (doi(r[k]) for k in ("updated_paper_doi", "correction_DOI"))
        if not a or not n or a == n:
            raise ValueError((a, n))
        projected.append(
            (
                a,
                n,
                r["Crossref_label"],
                r["correction_year"],
                r["Original source visibly corrected"],
            )
        )
    if len(projected) != 3177 or len({t[0] for t in projected}) != len(projected):
        raise ValueError("Expected one record per paper")
    labels = Counter(t[-1] for t in projected)
    if sum(n for k, n in labels.items() if k in MULTI) != 153:
        raise ValueError("Unexpected publisher label distribution")
    dest.mkdir(parents=True, exist_ok=True)
    for name, values in [
        (
            "visibility.csv",
            [
                (
                    "article_doi",
                    "notice_doi",
                    "reference_label",
                    "reference_year",
                    "published_visibility",
                ),
                *sorted(projected),
            ],
        ),
        ("reference.csv", [("article_doi", "notice_doi"), *(t[:2] for t in sorted(projected))]),
        ("origins.txt", [(t[0],) for t in sorted(projected)]),
    ]:
        with (dest / name).open("x", newline="", encoding="utf-8") as f:
            csv.writer(f, lineterminator="\n").writerows(values) if name.endswith(
                ".csv"
            ) else f.writelines(t[0] + "\n" for t in values)
    print(CREDIT, labels)


if __name__ == "__main__":
    prepare(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else OUT)
