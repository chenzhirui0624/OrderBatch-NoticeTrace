"""Publisher records for groups of MED notices referring to the same PMID."""

import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET

from frontiers_collect import extra_metadata, get_file

from noticetrace.collect import doi, search
from noticetrace.genres import examine
from noticetrace.jats import inspect

JOURNALS = {
    "fpls": ("Front Plant Sci", "plant-science"),
    "fmicb": ("Front Microbiol", "microbiology"),
    "fimmu": ("Front Immunol", "immunology"),
    "fphar": ("Front Pharmacol", "pharmacology"),
    "fonc": ("Front Oncol", "oncology"),
    "fmed": ("Front Med (Lausanne)", "medicine"),
}


def query(name):
    return (
        'SRC:MED AND PUB_TYPE:"Published Erratum" AND FIRST_PDATE:[2016-01-01 TO 2025-12-31] AND JOURNAL:"'
        + name
        + '"'
    )


def search_all(cache, folder):
    data = {}
    for key, (name, _) in JOURNALS.items():
        p = folder / (key + ".json")
        if not p.exists():
            log = []
            rows = list(search(query(name), cache, log))
            print(name, len(rows), sorted(set(x["journal"] for x in rows)), flush=True)
            if not rows or {x["journal"] for x in rows} != {name}:
                raise ValueError("Unexpected journal")
            write(p, dict(journal=name, requests=log, records=rows))
        data[key] = read(p)
    return data


def write(p, x):
    p.write_text(
        json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )


def read(p):
    return json.loads(p.read_text(encoding="utf-8"))


def frame(catalogues):
    by_paper = defaultdict(set)
    by_notice = defaultdict(set)
    missing = 0
    total = 0
    ids = []
    for key, entry in catalogues.items():
        group = entry["records"]
        name = JOURNALS[key][0]
        if (
            not group
            or {x["journal"] for x in group} != {name}
            or len(group) != entry["requests"][-1]["hit_count"]
        ):
            raise ValueError("Unexpected catalogue")
        for r in group:
            total += 1
            n = doi(r["doi"])
            targets = {
                str(a["id"])
                for a in r["relations"]
                if a["type"] == "Erratum for" and a["source"] == "MED" and str(a["id"]).isdigit()
            }
            if not n or not targets:
                missing += 1
                continue
            ids.append(n)
            for t in targets:
                by_paper[t].add(n)
                by_notice[n].add(t)
    eligible = sorted(
        [a for a, ns in by_paper.items() if len(ns) > 1],
        key=lambda a: hashlib.sha256(a.encode()).hexdigest(),
    )
    chosen = eligible[:60]
    keys = sorted({n for a in chosen for n in by_paper[a]})
    selection = []
    for i, key in enumerate(keys, 1):
        match = re.fullmatch(r"10\.3389/([a-z]+)\.[0-9]{4}\.[0-9]+", key)
        j = JOURNALS.get(match[1], ("", ""))[1] if match else ""
        selection.append(
            dict(
                id=f"M{i:03}",
                notice=key,
                journal=j,
                selection="multiple",
                pmids=sorted(by_notice[key]),
                group_ids=sorted(set(chosen) & by_notice[key]),
            )
        )
    return dict(
        records=total,
        other=missing,
        duplicate=len(ids) - len(set(ids)),
        unique_pmids=len(by_paper),
        eligible=eligible,
        selected=chosen,
        documents=selection,
    )


def collect(root, cache, lists_only=False):
    root.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)
    rows = frame(search_all(cache, root))
    print({k: (len(v) if isinstance(v, list) else v) for k, v in rows.items()}, flush=True)
    write(root / "selection.json", rows)
    if lists_only:
        return
    (root / "xml").mkdir(exist_ok=True)
    items = []
    for item in rows["documents"]:
        row = dict(item)
        key = row["notice"]
        for suffix, kind in [("xml", "xml"), ("full", "html")]:
            if not row["journal"]:
                row[kind] = {"status": 0, "sha256": "", "url": ""}
                continue
            response, raw = get_file(key, suffix, cache, row["journal"])
            for retry in [1, 2]:
                if response["status"] not in {0, 408, 429, 500, 502, 503, 504}:
                    break
                p = cache / ("retry" + str(retry))
                p.mkdir(exist_ok=True)
                row.setdefault(kind + "_previous", []).append(response)
                response, raw = get_file(key, suffix, p, row["journal"])
                if response["status"] == 200:
                    target = cache / (key.split("/")[1] + "." + suffix)
                    target.write_bytes(raw)
                    write(Path(str(target) + ".json"), response)
            row[kind] = response
            if kind == "xml" and response["status"] == 200:
                try:
                    projected = extra_metadata(raw)
                except (ET.ParseError, AttributeError):
                    continue
                if inspect(raw)[1] != inspect(projected)[1] or examine(raw) != examine(projected):
                    raise ValueError("Projection drift")
                (root / "xml" / (row["id"] + ".xml")).write_bytes(projected)
        items.append(row)
        write(root / "ledger.json", items)
        print(row["id"], key, row["xml"]["status"], row["html"]["status"], flush=True)


if __name__ == "__main__":
    collect(Path(sys.argv[1]), Path(sys.argv[2]), "--catalogue" in sys.argv[3:])
