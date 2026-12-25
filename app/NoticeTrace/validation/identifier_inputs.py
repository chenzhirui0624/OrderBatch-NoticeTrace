"""Prepare post hoc candidate DOIs for a new follow search.

With --reproject, recover previously omitted identifier fields from the original
publisher responses after verifying their SHA-256 and the old and new XML views.
"""

import argparse
import csv
import json
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET

from frontiers_collect import extra_metadata

from noticetrace.collect import doi
from noticetrace.genres import examine
from noticetrace.jats import HREF, inspect

EX = Path(__file__).resolve().parents[1] / "examples"
OUT = EX / "identifiers"
GROUPS = ("frontiers", "replication", "challenge")
CONTROL = "Supplemental article lookup for link attributes, object IDs and page buttons, seven Frontiers journals"


def reduce_again(body):
    ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")
    root = ET.fromstring(body)
    for item in root.findall("front/article-meta/related-article"):
        item.attrib.pop("ext-link-type", None)
        for tag in item.findall("object-id"):
            item.remove(tag)
    return ET.tostring(root, encoding="utf-8") + b"\n"


def previous():
    return {
        key.name: sha256(reduce_again(key.read_bytes())).hexdigest()
        for name in GROUPS
        for key in sorted((EX / name / "xml").glob("*.xml"))
    }


def reproject(cache):
    replace = {}
    for folder in GROUPS:
        base = EX / folder
        for row in json.loads((base / "ledger.json").read_text(encoding="utf8")):
            raw = (
                cache / (folder + "-cache") / (row["notice"].split("/")[1] + ".xml")
            ).read_bytes()
            target = base / "xml" / (row["id"] + ".xml")
            if sha256(raw).hexdigest() != row["xml"]["sha256"]:
                raise ValueError(target)
            original = extra_metadata(raw, identifiers=False)
            new = extra_metadata(raw)
            if target.read_bytes() not in (original, new) or reduce_again(new) != original:
                raise ValueError(("Different old XML", target))
            if not (
                inspect(raw)[1] == inspect(original)[1] == inspect(new)[1]
                and examine(raw) == examine(original) == examine(new)
            ):
                raise ValueError(("Changed baseline", target))
            replace[target] = new
    if len(replace) != 342:
        raise ValueError("Incomplete projections")
    for path, value in replace.items():
        path.write_bytes(value)
    print("Rechecked raw digests, original XML and unchanged pairs and signals", len(replace))


def seeds():
    keys = set()
    for name in GROUPS:
        directory = EX / name
        with (directory / "buttons.csv").open(encoding="utf-8-sig", newline="") as fp:
            keys.update(x["article_doi"] for x in csv.DictReader(fp))
        for path in sorted((directory / "xml").glob("*.xml")):
            root = ET.fromstring(path.read_bytes())
            if root.get("article-type") != "correction":
                continue
            for item in root.findall(
                "front/article-meta/related-article[@related-article-type='corrected-article']"
            ):
                keys.add(doi(item.get(HREF)))
                keys.update(doi(x.text) for x in item.findall(".//object-id"))
    return sorted(keys - {""})


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--reproject", type=Path)
    p.add_argument("--out", type=Path, default=OUT)
    a = p.parse_args()
    if a.reproject:
        reproject(a.reproject)
    a.out.mkdir(parents=True, exist_ok=True)
    cards = seeds()
    print("Distinct possible targets", len(cards))
    for name, value in [
        ("origins.txt", "".join(d + "\n" for d in cards)),
        ("original_projections.json", json.dumps(previous(), sort_keys=True, indent=2) + "\n"),
    ]:
        with (a.out / name).open("x", encoding="utf-8") as f:
            f.write(value)
