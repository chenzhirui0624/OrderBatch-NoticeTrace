"""Collect three adjacent disciplines after fixing the subtype check."""

import hashlib
import json
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import urlencode
from xml.etree import ElementTree as ET

from frontiers_collect import TYPES, extra_metadata, get_file

from noticetrace.collect import get
from noticetrace.genres import examine
from noticetrace.jats import inspect
from noticetrace.leads import PREFIX, normalize

JOURNALS = {
    "education": ("2504-284X", "feduc"),
    "political-science": ("2673-3145", "fpos"),
    "sociology": ("2297-7775", "fsoc"),
}
CHALLENGE = {
    "psychology": ("1664-1078", "fpsyg"),
    "public-health": ("2296-2565", "fpubh"),
    "neuroscience": ("1662-453X", "fnins"),
}


def store(dest, data):
    dest.write_text(
        json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )


def download(name, cache):
    issn, stem = {**JOURNALS, **CHALLENGE}[name]
    docs = {}
    log = []
    periods = [
        (f"{y}-01-01", f"{y}-12-31") for y in ([2021] if name in CHALLENGE else range(2020, 2026))
    ]
    if name in {"public-health", "neuroscience"}:
        periods = [
            ("2021-" + a, "2021-" + b)
            for a, b in [
                ("01-01", "03-31"),
                ("04-01", "06-30"),
                ("07-01", "09-30"),
                ("10-01", "12-31"),
            ]
        ]
    for start, end in periods:
        mark = "*"
        expected = None
        seen = 0
        while True:
            q = f"issn:{issn},type:journal-article,from-pub-date:{start},until-pub-date:{end}"
            url = "https://api.crossref.org/works?" + urlencode(
                dict(
                    filter=q,
                    rows=1000,
                    select="DOI,title,subtitle,published,ISSN,update-to",
                    cursor=mark,
                )
            )
            packet = get(url, cache)
            if packet["status"] != 200:
                raise RuntimeError((packet["status"], url))
            m = packet["data"]["message"]
            if expected is None:
                expected = m["total-results"]
            assert expected == m["total-results"]
            log.append(
                dict(
                    url=url,
                    time=packet["time"],
                    sha256=packet["sha256"],
                    n=len(m["items"]),
                    total=expected,
                )
            )
            print(name, start, expected, len(m["items"]), file=sys.stderr, flush=True)
            for row in m["items"]:
                doi = row["DOI"].lower()
                assert issn in row["ISSN"] and doi not in docs, doi
                seen += 1
                docs[doi] = dict(
                    title=" ".join(row.get("title", []) + row.get("subtitle", [])),
                    year=row["published"]["date-parts"][0][0],
                    types=[x.get("type", "").lower() for x in row.get("update-to", [])],
                )
            if seen == expected:
                break
            if not m["items"] or seen > expected:
                raise ValueError("Inconsistent page totals")
            mark = m["next-cursor"]
    return dict(journal=name, issn=issn, records=docs, requests=log)


def selection(frame):
    controls = []
    keep = {}
    for doi, v in frame["records"].items():
        t = normalize(v["title"])
        label = bool(PREFIX.match(t))
        typed = bool(set(v["types"]) & TYPES)
        if typed or label:
            keep[doi] = "both" if label and typed else ("label" if label else "relation")
        elif re.match(r"^(?:general )?commentary\b", t):
            controls.append(doi)
    for k in sorted(controls, key=lambda s: hashlib.sha256(s.encode()).hexdigest())[
        : None if frame["journal"] in CHALLENGE else 10
    ]:
        keep[k] = "comparison"
    return sorted(keep.items()), len(controls)


def acquire(base, cache):
    cache.mkdir(parents=True, exist_ok=True)
    (base / "xml").mkdir(parents=True, exist_ok=True)
    frames = []
    diagnostic = base.name == "challenge"
    initial = "D" if diagnostic else "R"
    for journal in CHALLENGE if diagnostic else JOURNALS:
        p = base / (journal + ".json")
        if not p.exists():
            store(p, download(journal, cache))
        frames.append(json.loads(p.read_text(encoding="utf-8")))
    data = []
    for j in frames:
        name = j["journal"]
        picked, total = selection(j)
        print(name, len(j["records"]), len(picked), total, flush=True)
        for doi, by in picked:
            data.append(
                dict(id=f"{initial}{len(data) + 1:03}", journal=name, notice=doi, selection=by)
            )
    print("Total", len(data), flush=True)
    for row in data:
        doi = row["notice"]
        idx = row["id"]
        for kind, tag in [("xml", "xml"), ("full", "html")]:
            path = cache / (doi.split("/")[1] + "." + kind)
            first, raw = get_file(doi, kind, cache, row["journal"])
            for attempt in [1, 2]:
                if first["status"] not in {0, 408, 500, 502, 503, 504}:
                    break
                hist = cache / ("retry" + str(attempt))
                hist.mkdir(exist_ok=True)
                retry, body = get_file(doi, kind, hist, row["journal"])
                if retry["status"] == 200:
                    shutil.copy(
                        path.with_suffix("." + kind + ".json"), Path(str(path) + ".initial.json")
                    )
                    for f in [path, Path(str(path) + ".json")]:
                        shutil.copy(hist / f.name, f)
                    first, raw = retry, body
            row[tag] = first
            saved = Path(str(path) + ".initial.json")
            if saved.exists():
                row[tag + "_retry"] = json.loads(saved.read_text())
            if kind == "xml":
                rec, links = inspect(raw)
                if first["status"] == 200 and rec["status"] not in (
                    "unreadable",
                    "unsupported_entity_declaration",
                ):
                    try:
                        projected = extra_metadata(raw)
                    except (AttributeError, ET.ParseError):
                        continue
                    assert inspect(projected)[1] == links and examine(projected) == examine(raw)
                    (base / "xml" / (idx + ".xml")).write_bytes(projected)
        print(idx, doi, row["xml"]["status"], row["html"]["status"], flush=True)
        store(base / "ledger.json", data)


if __name__ == "__main__":
    acquire(*map(Path, sys.argv[1:]))
