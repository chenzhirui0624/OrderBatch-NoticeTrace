"""Build a locked pair list from a publisher projection, keeping the seed file separate."""

import argparse
import csv
import json
import re
from pathlib import Path

from publisher_sample import select, source

HERE = Path(__file__).resolve().parents[1] / "examples"


def targets(reference):
    selected = select(reference["catalogue"])
    observations = reference["observations"]
    if len(selected) != len(observations):
        raise ValueError("Different number of selected and collected documents")
    pairs = set()
    for a, item in zip(selected, observations):
        if not all(item.get(k) == v for k, v in a.items()) or item["url"] != source(a):
            raise ValueError("Publisher sample changed")
        if item["state"] != "included":
            if item["targets"]:
                raise ValueError("Unusable record has article DOI")
            continue
        n = item["notice_doi"]
        raw = [
            re.sub(r"^(?:info:doi/|https?://(?:dx\.)?doi\.org/|doi:\s*)", "", u.strip().lower())
            for u in item["hrefs"]
        ]
        expected = {v for v in raw if re.fullmatch(r"10\.\d{4,9}/\S+", v) and v != n}
        if item["status"] != 200 or not expected or sorted(expected) != item["targets"]:
            raise ValueError("Publisher target mismatch")
        pairs.update((a, n) for a in expected)
    return pairs


def old_pairs(root=HERE):
    def read(name):
        return json.loads((root / (name + ".json")).read_text(encoding="utf-8"))

    old = {
        tuple(pair) for name in ("external", "candidates", "follow") for pair in read(name)["pairs"]
    }
    cal = read("calendar2024")
    for n in cal["notices"].values():
        for e in n["relations"]:
            if e["type"] == "Erratum for" and e["source"] == "MED" and e["id"] in cal["articles"]:
                old.add((cal["articles"][e["id"]]["doi"].lower(), n["doi"].lower()))
    return old


def prepare(path, folder):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    raw = targets(data)
    overlap = raw & old_pairs()
    pairs = sorted(raw - overlap)
    seeds = sorted({a for a, n in pairs})
    print(
        "Publisher targets",
        len(raw),
        "excluded overlap",
        len(overlap),
        "reference pairs",
        len(pairs),
        "unique source DOIs",
        len(seeds),
    )
    folder = Path(folder)
    folder.mkdir(exist_ok=False, parents=True)
    with (folder / "reference.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["article_doi", "notice_doi"])
        w.writerows(pairs)
    (folder / "origins.txt").write_text("".join(a + "\n" for a in seeds), encoding="utf-8")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input")
    p.add_argument("--out", required=True)
    opt = p.parse_args()
    prepare(opt.input, opt.out)
