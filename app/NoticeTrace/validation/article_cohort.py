"""Enumerate an article cohort first, then the same publishers' correction metadata."""

import argparse
import csv
import json
from pathlib import Path
from urllib.parse import urlencode

from publisher_sample import extract, fetch, source

JOURNALS = {"pclm": "PLOS Climate", "pdig": "PLOS Digital Health"}
CUTOFF = "2026-12-21"


def save(path, data):
    with path.open("x", encoding="utf-8") as f:
        json.dump(data, f, sort_keys=True, indent=2)
        f.write("\n")


def gather(cache, article):
    rows, requests, seen = [], [], set()
    end = "2025-12-31" if article else CUTOFF
    kind = "Research Article" if article else "Correction"
    key = "article_doi" if article else "notice_doi"
    for code, journal in JOURNALS.items():
        q = f'doc_type:full AND journal:"{journal}" AND article_type:"{kind}" AND publication_date:[2023-01-01T00:00:00Z TO {end}T23:59:59Z]'
        params = dict(
            q=q, fl="id,article_type,journal,publication_date", rows=1000, wt="json", sort="id asc"
        )
        data, info = fetch("https://api.plos.org/search?" + urlencode(params), cache)
        result = json.loads(data)["response"]
        if result["start"] or result["numFound"] != len(result["docs"]):
            raise ValueError("Pagination required")
        requests.append(dict(**info, total=result["numFound"], journal=code))
        for d in result["docs"]:
            u = d["id"].lower()
            date = d["publication_date"][:10]
            if (
                u in seen
                or not u.startswith("10.1371/journal." + code + ".")
                or d["article_type"] != kind
                or d["journal"] != journal
                or not "2023-01-01" <= date <= end
            ):
                raise ValueError("Article directory mismatch")
            seen.add(u)
            rows.append({key: u, "journal": code, "date": date})
        print(kind, journal, result["numFound"], flush=True)
    return dict(requests=requests, catalogue=rows)


def members(frame):
    seeds = {r["article_doi"] for r in frame["catalogue"]}
    if len(seeds) != len(frame["catalogue"]) or not seeds:
        raise ValueError("Article frame changed")
    return seeds


def positives(frame, notices):
    seeds = members(frame)
    return sorted(
        {(a, n["notice_doi"]) for n in notices["observations"] for a in n["targets"] if a in seeds}
    )


def collect(cache, out):
    cache.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=False)
    frame = gather(cache, True)
    save(out / "articles.json", frame)
    with (out / "origins.txt").open("x", encoding="utf-8") as f:
        f.writelines(v + "\n" for v in sorted(members(frame)))
    notices = gather(cache, False)
    records = []
    for i, r in enumerate(notices["catalogue"], 1):
        raw, meta = fetch(source(r), cache)
        obs = {**r, **meta, **extract(raw, r["notice_doi"])}
        records.append(obs)
        print(i, r["notice_doi"], obs["state"], flush=True)
    notices["observations"] = records
    save(out / "notices.json", notices)
    with (out / "reference.csv").open("x", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["article_doi", "notice_doi"])
        w.writerows(positives(frame, notices))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cache", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    opt = p.parse_args()
    collect(opt.cache, opt.out)
