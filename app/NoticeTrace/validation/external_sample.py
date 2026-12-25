"""Reconstruct a CC BY 4.0 DOI-pair subset of Hepkema (2026), Zenodo."""

import csv
import io
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

SOURCE = "https://zenodo.org/api/records/21133475/files/Corrected_papers_data.csv/content"
DIGEST = "22d9b1569451b3db218ee89c19f50adf7a4f2a3b3d6c9cae06e5ffd287056efe"


def main():
    raw = urlopen(SOURCE, timeout=90).read()
    if sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Upstream file differs from archived checksum")
    data = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")), delimiter=";")
    pairs = {
        (r["updated_paper_doi"].strip().lower(), r["correction_DOI"].strip().lower()) for r in data
    }
    if len(pairs) != 3177:
        raise ValueError("Unexpected number of distinct pairs")
    selected = sorted(pairs, key=lambda p: sha256("\t".join(p).encode()).digest())[:32]
    dest = Path(__file__).resolve().parents[1] / "examples/external.csv"
    with dest.open("w", newline="", encoding="utf-8") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["article_doi", "notice_doi"])
        out.writerows(selected)
    print(dest)


if __name__ == "__main__":
    main()
