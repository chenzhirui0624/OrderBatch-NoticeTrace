"""Prepare a manifest of saved pages. Omit classifications and expected answers."""

import csv
import json
import sys
from pathlib import Path

EX = Path(__file__).resolve().parents[1] / "examples"


def publisher():
    cases = {
        r["id"]: r
        for r in csv.DictReader(
            (EX / "publisher_review.csv").open(encoding="utf-8-sig", newline="")
        )
    }
    archive = json.loads((EX / "publisher_anchors.json").read_text())
    bases = json.loads((EX / "technical/bases.json").read_text())
    for entry in archive:
        r = cases[entry["id"]]
        key, side = entry["id"], entry["side"]
        target = "a" if side == "n" else "n"
        name = entry["route"] + "/" + key + "_" + side + ".html"
        yield dict(
            file=name,
            final=bases.get(name, entry["url"]),
            key=key + "_" + side + "_" + entry["route"],
            url=entry["url"],
            status=int(entry["status"]),
            sha256=entry["sha256"],
            target=r["article_doi" if target == "a" else "notice_doi"],
            link=r[target + "_url"],
        )


def frontiers(which):
    for entry in json.loads((EX / which / "ledger.json").read_text()):
        yield dict(
            file=entry["notice"].split("/")[1] + ".full",
            key=entry["id"],
            url=entry["html"]["url"],
            status=entry["html"]["status"],
            sha256=entry["html"]["sha256"],
        )


if __name__ == "__main__":
    if sys.argv[1] == "news":
        f = EX / "news/observation.json"
        rows = [json.loads(f.read_text())["request"]]
    elif sys.argv[1] == "publisher":
        rows = list(publisher())
    elif sys.argv[1] in ("frontiers", "replication", "challenge", "repeated"):
        rows = list(frontiers(sys.argv[1]))
    else:
        raise ValueError("Expected publisher, news or frontiers")
    print(json.dumps(rows, sort_keys=True, indent=2))
