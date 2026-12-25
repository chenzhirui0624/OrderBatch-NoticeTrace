"""Controlled alterations of XML metadata, kept separate from natural cases.

No changes to input files. No calls to any resolver or network.
"""

import csv
import hashlib
import json
import statistics
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from scale import indexed, nested

from noticetrace.genres import examine
from noticetrace.jats import HREF, inspect
from noticetrace.targets import state

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"
TARGET = "10.9999/noticetrace-fixture"


def check(value, message):
    if not value:
        raise ValueError(message)


def variants(raw):
    # Start with a fresh tree for each single independent alteration.
    for name in ["type", "relation", "title", "target", "add_pair"]:
        doc = ET.fromstring(raw)
        meta = doc.find("front/article-meta")
        tags = meta.findall("related-article[@related-article-type='corrected-article']")
        if doc.get("article-type") == "correction" and tags:
            if name == "type":
                doc.set("article-type", "other")
            if name == "relation":
                for t in tags:
                    t.set("related-article-type", "reviewed-article")
            if name == "title":
                t = meta.find("title-group/article-title")
                t.text = "Commentary: " + t.text
            if name == "target":
                for t in tags:
                    t.set(HREF, TARGET)
            if name == "add_pair":
                continue
        elif name == "add_pair":
            doc.set("article-type", "correction")
            ET.SubElement(
                meta, "related-article", {"related-article-type": "corrected-article", HREF: TARGET}
            )
        else:
            continue
        yield name, ET.tostring(doc, encoding="utf-8")


def stress():
    with (EX / "replication/buttons.csv").open(encoding="utf-8-sig", newline="") as f:
        buttons = list(csv.DictReader(f))
    rows = []
    for p in sorted((EX / "replication/xml").glob("*.xml")):
        original = p.read_bytes()
        source = examine(original)
        check(source["flag"] == "no_rule_trigger", p)
        check(TARGET.encode() not in original, p)
        for action, content in variants(original):
            changed = examine(content)
            check(changed["document_doi"] == source["document_doi"] and changed != source, p)
            check((int(changed["typed_pairs"]) == 0) == (action in ("type", "relation")), p)
            focus = {r["article_doi"] for r in buttons if r["notice_doi"] == source["document_doi"]}
            before = state({r["article_doi"] for r in inspect(original)[1]}, focus)
            after = state({r["article_doi"] for r in inspect(content)[1]}, focus)
            rows.append(
                dict(
                    id=p.stem,
                    alteration=action,
                    before=before,
                    after=after,
                    original_count=int(source["typed_pairs"]),
                    new_count=int(changed["typed_pairs"]),
                    flag=changed["flag"],
                    signal=int(
                        changed["flag"]
                        in {"other_genre", "label_without_typed_pair", "incomplete_pair"}
                    ),
                )
            )
    out = {}
    for key in sorted({x["alteration"] for x in rows}):
        group = [x for x in rows if x["alteration"] == key]
        out[key] = dict(
            variants=len(group),
            signals=sum(x["signal"] for x in group),
            transitions=dict(Counter(x["before"] + "-" + x["after"] for x in group)),
            flags=dict(Counter(x["flag"] for x in group)),
        )
    return out, rows


def verify_scale():
    # Verify decisions and summaries without treating fresh timing values as constants.
    actual = json.loads((ROOT / "validation/scale.json").read_text(encoding="utf-8"))
    with (EX / "titles/catalogue.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = sorted(
            csv.DictReader(f), key=lambda r: hashlib.sha256(r["doi"].lower().encode()).hexdigest()
        )
    out = {}
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "part.csv"
        for run in actual["runs"]:
            n = run["n"]
            with path.open("w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows[:n])
            obs = indexed(path)
            check(
                obs == nested(path)
                and len(obs) == run["queries"]
                and sum(bool(t) for _, __, t in obs) == run["proposals"],
                "Scaling decisions differ",
            )
            key = hashlib.sha256(json.dumps(obs).encode()).hexdigest()
            check(key == run["digest"], "Scaling input changed")
            out[str(n)] = {"digest": key}
            for method, value in run["methods"].items():
                times = value["wall_ms"]
                p = value["profile"]
                check(
                    len(times) == actual["rounds"]
                    and p["peak_python_bytes"] > 0
                    and min(times) > 0,
                    "Incomplete measurements",
                )
                q = statistics.quantiles(times, n=4, method="inclusive")
                check(
                    [p[k] for k in ["min_ms", "lo_ms", "median_ms", "hi_ms", "max_ms"]]
                    == [min(times), *q, max(times)],
                    "Timing summary differs",
                )
                out[str(n)][method] = p
    return out


if __name__ == "__main__":
    print(stress()[0])
    print(
        "Verified measurement summaries and matched output digests for",
        len(verify_scale()),
        "catalogue sizes.",
    )
