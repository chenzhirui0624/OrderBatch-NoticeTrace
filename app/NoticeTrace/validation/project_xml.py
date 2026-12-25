"""Keep an offline, metadata-only projection of JATS. No publisher prose or figures."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET

from noticetrace.jats import HREF, inspect


def project(raw):
    root = ET.fromstring(raw)
    tree = ET.Element("article", {"article-type": root.get("article-type", "")})
    meta = ET.SubElement(ET.SubElement(tree, "front"), "article-meta")
    prefix = "./front/article-meta/"
    for el in root.findall(prefix + "article-id[@pub-id-type='doi']"):
        ET.SubElement(meta, "article-id", {"pub-id-type": "doi"}).text = el.text
    for el in root.findall(prefix + "pub-date"):
        dt = ET.SubElement(
            meta,
            "pub-date",
            {
                key: value
                for key, value in el.items()
                if key in {"date-type", "publication-format", "pub-type"}
            },
        )
        for kind in ("year", "month", "day"):
            if el.find(kind) is not None:
                ET.SubElement(dt, kind).text = el.findtext(kind)
    for el in root.findall(prefix + "related-article[@related-article-type='corrected-article']"):
        ET.SubElement(
            meta,
            "related-article",
            {"related-article-type": "corrected-article", HREF: el.get(HREF, "")},
        )
    ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")
    return ET.tostring(tree, encoding="utf-8") + b"\n"


def retain(index, cache, out):
    records = json.loads(index.read_text(encoding="utf-8"))
    if isinstance(records, dict):
        records = records["observations"]
    out.mkdir(exist_ok=False, parents=True)
    for i, r in enumerate(records, 1):
        if r["status"] != 200:
            continue
        raw = (cache / (sha256(r["url"].encode()).hexdigest() + ".raw")).read_bytes()
        if sha256(raw).hexdigest() != r["sha256"]:
            raise ValueError("Unverified XML")
        view = project(raw)
        obs, rows = inspect(raw)
        reduced, records2 = inspect(view)
        for entry in (obs, reduced):
            entry.pop("sha256")
        if obs != reduced or rows != records2 or obs["notice_doi"] != r["notice_doi"]:
            raise ValueError("XML projection changed the record")
        (out / (str(i).zfill(3) + ".xml")).write_bytes(view)
    print(out, len(list(out.glob("*.xml"))), "JATS metadata projections")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("index", type=Path)
    p.add_argument("--cache", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    retain(a.index, a.cache, a.out)
