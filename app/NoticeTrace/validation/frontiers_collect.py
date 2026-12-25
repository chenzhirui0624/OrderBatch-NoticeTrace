"""Recollect the journal supplement. Raw documents stay outside the distribution."""

import csv
import hashlib
import json
import re
import subprocess
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree as ET

from project_xml import project
from title_catalogue import fetch, materialize

from noticetrace.jats import inspect
from noticetrace.leads import screen

JOURNAL = dict(
    issn="2297-900X", journal="Frontiers in Communication", group="additional", print_issn=""
)
TYPES = {"correction", "corrigendum", "erratum"}


def cues(base):
    keys = defaultdict(set)
    records = json.loads((base / "records.json").read_text(encoding="utf-8"))[0]["records"]
    for r in records:
        key = r["DOI"].lower()
        if re.search(
            r"\b(correction|erratum|corrigendum)\b",
            " ".join(r.get("title", []) + r.get("subtitle", [])),
            re.I,
        ):
            keys[key].add("text")
        for field in ("update-to", "updated-by"):
            for entry in r.get(field, []):
                if entry.get("type", "").lower() in TYPES:
                    keys[key if field == "update-to" else entry["DOI"].lower()].add(field)
    for row in screen(base / "catalogue.csv")[0]:
        if row["status"] == "lead":
            keys[row["notice_doi"]].add("screen")
    return {k: sorted(v) for k, v in sorted(keys.items())}


def get_file(doi, format, cache, journal="communication"):
    assert re.fullmatch(
        r"10\.3389/(?:fcomm|feduc|fsoc|fpos|fpsyg|fpubh|fnins|fpls|fmicb|fimmu|fphar|fonc|fmed)\.\d{4}\.\d+",
        doi,
    ), doi
    url = "https://www.frontiersin.org/journals/" + journal + "/articles/" + doi + "/" + format
    out = cache / (doi.split("/")[1] + "." + format)
    log = Path(str(out) + ".json")
    if not log.exists():
        time.sleep(1.1)
        p = subprocess.run(
            [
                "curl",
                "--compressed",
                "-sSL",
                "--max-time",
                "35",
                "--connect-timeout",
                "12",
                "--retry",
                "1",
                "--retry-max-time",
                "42",
                "-w",
                "%{http_code}\t%{url_effective}\t%{content_type}",
                "-o",
                str(out),
                url,
            ],
            capture_output=True,
        )
        code, final, mime = p.stdout.decode().split("\t")
        info = dict(
            url=url,
            time=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            status=int(code),
            final=final,
            mime=mime,
            sha256=hashlib.sha256(out.read_bytes()).hexdigest() if out.exists() else "",
        )
        log.write_text(json.dumps(info))
    info = json.loads(log.read_text())
    raw = out.read_bytes() if out.exists() else b""
    if info["sha256"]:
        assert hashlib.sha256(raw).hexdigest() == info["sha256"]
    return info, raw


def extra_metadata(raw, identifiers=True):
    # Post hoc: retain the journal's displayed categories, title and relationship tags.
    reduced = ET.fromstring(project(raw))
    original = ET.fromstring(raw).find("./front/article-meta")
    meta = reduced.find("./front/article-meta")
    for tag in list(meta.findall("related-article")):
        meta.remove(tag)
    titles = ET.SubElement(meta, "title-group")
    ET.SubElement(titles, "article-title").text = "".join(
        original.find("title-group/article-title").itertext()
    )
    cat = ET.SubElement(meta, "article-categories")
    for subject in original.findall("article-categories/subj-group/subject"):
        ET.SubElement(ET.SubElement(cat, "subj-group"), "subject").text = "".join(
            subject.itertext()
        )
    key = "{http://www.w3.org/1999/xlink}href"
    for relation in original.findall("related-article"):
        el = ET.SubElement(
            meta,
            "related-article",
            {k: v for k, v in relation.attrib.items() if k in [key, "related-article-type"]},
        )
        if identifiers:
            if "ext-link-type" in relation.attrib:
                el.set("ext-link-type", relation.attrib["ext-link-type"])
            for child in relation.iter("object-id"):
                attrs = {k: v for k, v in child.attrib.items() if k == "pub-id-type"}
                ET.SubElement(el, "object-id", attrs).text = "".join(child.itertext())
    return ET.tostring(reduced, encoding="utf-8") + b"\n"


def acquire(base, cache):
    cache.mkdir(exist_ok=True, parents=True)
    base.mkdir(exist_ok=True, parents=True)
    if not (base / "records.json").exists():
        records = [fetch(JOURNAL, cache)]
        (base / "records.json").write_text(
            json.dumps(records, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n",
            encoding="utf-8",
        )
        materialize(records, base / "catalogue.csv")
    (base / "xml").mkdir(exist_ok=True)
    data = []
    pairs = []
    screen_keys = cues(base)
    print("Candidates", len(screen_keys), flush=True)
    for n, (doi, by) in enumerate(screen_keys.items(), 1):
        idx = f"F{n:03}"
        xml, raw = get_file(doi, "xml", cache)
        html, _ = get_file(doi, "full", cache)
        rec, links = inspect(raw)
        if xml["status"] == 200 and rec["status"] not in (
            "unreadable",
            "unsupported_entity_declaration",
        ):
            projected = extra_metadata(raw)
            check, again = inspect(projected)
            assert (
                rec["status"] == check["status"]
                and links == again
                and (not links or rec["notice_doi"] == doi)
            )
            (base / "xml" / (idx + ".xml")).write_bytes(projected)
            pairs += links
        data.append(dict(id=idx, notice=doi, cues=by, xml=xml, html=html, status=rec["status"]))
        print(idx, doi, by, xml["status"], html["status"], rec["status"], len(links), flush=True)
    (base / "ledger.json").write_text(
        json.dumps(data, sort_keys=True, indent=2) + "\n", encoding="utf-8"
    )
    with (base / "reference.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=["article_doi", "notice_doi"], extrasaction="ignore", lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(sorted(pairs, key=lambda r: (r["article_doi"], r["notice_doi"])))
    (base / "origins.txt").write_text(
        "".join(a + "\n" for a in sorted({p["article_doi"] for p in pairs})), encoding="utf-8"
    )


if __name__ == "__main__":
    acquire(*map(Path, sys.argv[1:]))
