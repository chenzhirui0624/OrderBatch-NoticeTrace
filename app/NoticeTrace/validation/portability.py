"""Report whether each earlier XML has a DOI-valued object-id for comparison."""

import csv
import json
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET

from noticetrace.collect import doi
from noticetrace.jats import HREF, inspect

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "examples/publisher"
OUT = ROOT / "examples/identifiers/portability.csv"


def generate(cache):
    data = json.loads((BASE / "selection.json").read_text(encoding="utf8"))["observations"]
    for row in data:
        raw = (cache / (sha256(row["url"].encode()).hexdigest() + ".raw")).read_bytes()
        if sha256(raw).hexdigest() != row["sha256"]:
            raise ValueError("Metadata changed")
        root = ET.fromstring(raw)
        _, records = inspect(raw)
        if len(records) != 1:
            raise ValueError("Expected one strict pair")
        notice = records[0]["notice_doi"]
        for i, rel in enumerate(
            root.findall(
                "front/article-meta/related-article[@related-article-type='corrected-article']"
            ),
            1,
        ):
            ids = {doi(o.text) for o in rel.findall(".//object-id")} - {notice, ""}
            link = doi(rel.get(HREF))
            yield dict(
                source="eLife" if notice.startswith("10.7554/") else "PLOS",
                notice_doi=notice,
                raw_sha256=row["sha256"],
                position=str(i),
                link=link,
                embedded=" | ".join(sorted(ids)),
                state=("no_doi" if not ids else "same" if ids == {link} else "different"),
            )


def verify():
    data = json.loads((BASE / "selection.json").read_text(encoding="utf8"))["observations"]
    bydoi = {d["notice_doi"].lower(): d["sha256"] for d in data}
    with OUT.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if {r["notice_doi"]: r["raw_sha256"] for r in rows} != bydoi:
        raise ValueError("Incomplete list or altered files")
    return {
        k: dict(Counter(r["state"] for r in rows if r["source"] == k)) for k in ("PLOS", "eLife")
    }


if __name__ == "__main__":
    if len(sys.argv) > 1:
        rows = list(generate(Path(sys.argv[1])))
        if not OUT.exists():
            with OUT.open("x", encoding="utf-8-sig", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
                w.writeheader()
                w.writerows(rows)
        with OUT.open(encoding="utf-8-sig", newline="") as f:
            if rows != list(csv.DictReader(f)):
                raise ValueError("External replay differs")
    print(verify())
