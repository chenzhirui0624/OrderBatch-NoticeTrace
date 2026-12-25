"""Collect contextual evidence for the identifier checks. Fresh, post hoc lookups."""

import json
import sys
import time
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlencode

from verify_v4 import EX, assessment, read

from noticetrace.collect import CROSSREF, doi, get
from noticetrace.follow import follow
from noticetrace.identifiers import evidence
from noticetrace.jats import extract_directory

OUT = EX / "pathways"
FOLDER = EX / "repeated"
CONTROL = "Supplemental lookup of link attributes, objects, buttons and grouped articles in the repeated-notice exercise"
GROUPS = ("frontiers", "replication", "challenge", "repeated")


def relations(k, snapshot=None):
    folder = EX / k / "xml"
    log, _ = extract_directory(folder)
    return evidence(folder, log, snapshot)


def origins():
    keys = {doi(a["doi"]) for a in read(FOLDER / "pmids.json")["records"]}
    for x in assessment("repeated"):
        keys.update(x["html_button"].split("|"))
    for x in relations("repeated"):
        keys.add(x["href_doi"])
        keys.update(x["object_dois"].split(" | "))
    return sorted(keys - {""})


def title_ids():
    out = set()
    first = read(EX / "identifiers/follow.json")
    second = read(OUT / "follow.json")
    for group in GROUPS:
        for row in relations(group, second if group == "repeated" else first):
            out.update([row["href_doi"], row["mapped_doi"]])
            out.update(row["object_dois"].split(" | "))
    return sorted(out - {""})


def dump(path, data):
    with path.open("x", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        f.write("\n")


def titles(cache):
    ids = title_ids()
    rows = {}
    requests = []
    for i in range(0, len(ids), 30):
        batch = ids[i : i + 30]
        query = {
            "filter": ",".join("doi:" + d for d in batch),
            "rows": len(batch),
            "select": "DOI,title,subtitle,issued,container-title",
        }
        if not (
            cache
            / (sha256((CROSSREF[:-1] + "?" + urlencode(query)).encode()).hexdigest() + ".json")
        ).exists():
            time.sleep(1.2)
        result = get(CROSSREF[:-1] + "?" + urlencode(query), cache)
        receipt = {k: v for k, v in result.items() if k != "data"}
        requests.append(receipt)
        if result["status"] == 200:
            for r in result["data"]["message"]["items"]:
                key = doi(r["DOI"])
                if key not in batch or key in rows:
                    raise ValueError("Unexpected item")
                rows[key] = dict(
                    doi=key,
                    title=" ".join(
                        (" ".join(r.get("title", [])), " ".join(r.get("subtitle", [])))
                    ).strip(),
                    source=" ".join(r.get("container-title", [])),
                    date=r.get("issued", {}).get("date-parts", [[]])[0],
                    request=len(requests),
                )
        print(len(rows), "/", len(ids), result["status"], flush=True)
    for d in sorted(set(ids) - set(rows)):
        result = get(CROSSREF + d, cache)
        requests.append({k: v for k, v in result.items() if k != "data"})
        if result["status"] == 200:
            r = result["data"]["message"]
            if doi(r["DOI"]) != d:
                raise ValueError("Crossref returned a different work")
            rows[d] = dict(
                doi=d,
                title=" ".join(
                    (" ".join(r.get("title", [])), " ".join(r.get("subtitle", [])))
                ).strip(),
                source=" ".join(r.get("container-title", [])),
                date=r.get("issued", {}).get("date-parts", [[]])[0],
                request=len(requests),
            )
    return dict(keys=ids, requests=requests, records=rows)


if __name__ == "__main__":
    cache = Path(sys.argv[1])
    cache.mkdir(exist_ok=True, parents=True)
    OUT.mkdir(exist_ok=True)
    f = OUT / "origins.txt"
    if not f.exists():
        f.write_text("".join(v + "\n" for v in origins()), encoding="utf-8")
    if not (OUT / "follow.json").exists():
        data = follow(f, cache)
        data["meta"]["query"] = CONTROL
        dump(OUT / "follow.json", data)
    if not (OUT / "titles.json").exists():
        dump(OUT / "titles.json", titles(cache))
