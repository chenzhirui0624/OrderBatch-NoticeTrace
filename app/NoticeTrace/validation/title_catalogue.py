"""Collect journal records for the title-lead demonstration. Full caches stay local."""

import argparse
import csv
import json
import sys
from pathlib import Path
from urllib.parse import urlencode

from noticetrace.collect import doi, get

HERE = Path(__file__).resolve().parents[1] / "examples/titles"
FIELDS = "DOI,title,subtitle,published,ISSN,updated-by,update-to"
BASE = "https://api.crossref.org/works?"


def journals(folder=HERE):
    def read(name):
        with (folder / name).open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))

    prints = {r["issn"]: r["print_issn"] for r in read("print.csv")}
    return [dict(r, print_issn=prints.get(r["issn"], "")) for r in read("journals.csv")]


def fetch(journal, cache):
    records = {}
    ids = [v for v in (journal["issn"], journal["print_issn"]) if v]
    filters = (
        ",".join("issn:" + i for i in ids)
        + ",from-pub-date:2010-01-01,until-pub-date:2026-12-21,type:journal-article"
    )
    cursor, total, log = "*", None, []
    while True:
        u = BASE + urlencode({"filter": filters, "rows": 1000, "select": FIELDS, "cursor": cursor})
        d = get(u, cache)
        if d["status"] != 200:
            raise RuntimeError((d["status"], u))
        m = d["data"]["message"]
        if total is None:
            total = m["total-results"]
        if not total or m["total-results"] != total or not m["items"]:
            raise ValueError("Missing or changing Crossref results")
        log.append(
            {**{k: v for k, v in d.items() if k != "data"}, "n": len(m["items"]), "total": total}
        )
        print(journal["journal"], total, len(m["items"]), file=sys.stderr, flush=True)
        for item in m["items"]:
            key = doi(item["DOI"])
            if not key or key in records or not set(item["ISSN"]) & set(ids):
                raise ValueError(("Invalid or duplicate record", key, item.get("ISSN"), ids))
            records[key] = {k: v for k, v in item.items() if k in FIELDS.split(",")}
        if len(records) == total:
            return {**journal, "requests": log, "records": [records[k] for k in sorted(records)]}
        cursor = m["next-cursor"]
        if len(records) > total or not cursor:
            raise ValueError("Incomplete pages")


def entries(data):
    def main_title(item, key):
        value = (item.get(key) or [""])[0]
        return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value

    for j in data:
        for item in j["records"]:
            yield dict(
                journal=j["journal"],
                doi=doi(item["DOI"]),
                year=str(item["published"]["date-parts"][0][0]),
                title=main_title(item, "title"),
                subtitle=main_title(item, "subtitle"),
            )


def materialize(data, path):
    rows = list(entries(data))
    if len(set(r["doi"] for r in rows)) != len(rows):
        raise ValueError("Duplicate identifier")
    with path.open("x", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cache", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    a = p.parse_args()
    a.cache.mkdir(exist_ok=True, parents=True)
    if a.out.exists():
        p.error("Choose a new directory")
    data = [fetch(j, a.cache) for j in journals()]
    a.out.mkdir(exist_ok=False, parents=True)
    (a.out / "records.json").write_text(
        json.dumps(data, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n",
        encoding="utf-8",
    )
    materialize(data, a.out / "catalogue.csv")
