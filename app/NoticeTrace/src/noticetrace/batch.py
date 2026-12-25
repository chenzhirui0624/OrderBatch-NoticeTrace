"""Sampling multiple calendar windows and grouped retrieval with singleton fallback."""

import sys
import time
from datetime import date
from pathlib import Path
from urllib.parse import urlencode

from .collect import CROSSREF, crossref, doi, get, search


def query_batch(requested, cache):
    """Return projected Crossref work objects. One request per batch, no parallel calls."""
    params = {
        "filter": ",".join("doi:" + v for v in requested),
        "rows": len(requested),
        "select": "DOI,updated-by,update-to",
    }
    url = CROSSREF[:-1] + "?" + urlencode(params)
    time.sleep(0.65)  # in addition to the collector's 450 ms spacing
    result = get(url, cache)
    raw = result.get("data")
    data = raw.get("message") if isinstance(raw, dict) else None
    output = {}
    if result["status"] == 200 and isinstance(data, dict):
        base = {k: v for k, v in result.items() if k != "data"}
        duplicates, seen = set(), set()
        items = data.get("items")
        for item in items if isinstance(items, list) else []:
            if not isinstance(item, dict):
                continue
            d = doi(item.get("DOI"))
            if d not in requested:
                continue
            if d in seen:
                duplicates.add(d)
                continue
            seen.add(d)
            if any(
                not isinstance(item.get(k, []), list)
                or not all(isinstance(r, dict) for r in item.get(k, []))
                for k in ("updated-by", "update-to")
            ):
                continue
            rec = {**base, "DOI": item["DOI"]}
            for k in ("updated-by", "update-to"):
                rec[k] = [
                    {s: e.get(s, "") for s in ("DOI", "type", "source")} for e in item.get(k, [])
                ]
            output[d] = rec
        for d in duplicates:
            output.pop(d, None)
    for d in requested:
        if d not in output:
            output[d] = crossref(d, cache)
    return output


def grouped(ids, cache):
    records = {}
    ids = sorted(set(ids) - {""})
    queued = []
    for d in ids:
        if "," in d or len(d) > 90:
            records[d] = crossref(d, cache)
            continue
        queued.append(d)
        if len(queued) == 36 or sum(map(len, queued)) > 1200:
            records.update(query_batch(queued, cache))
            print(f"{len(records)}/{len(ids)} Crossref records", file=sys.stderr, flush=True)
            queued = []
    if queued:
        records.update(query_batch(queued, cache))
    return records


def calendar_sample(year, first_day, last_day, cache):
    if not 1 <= first_day <= last_day <= 28:
        raise ValueError("Use a day interval between 1 and 28 in each month")
    cache = Path(cache)
    cache.mkdir(parents=True, exist_ok=True)
    log, notices, articles, windows = [], {}, {}, []
    for m in range(1, 13):
        start, end = date(year, m, first_day), date(year, m, last_day)
        expr = f'PUB_TYPE:"Published Erratum" AND FIRST_PDATE:[{start} TO {end}] AND SRC:MED'
        current = {r["pmid"]: r for r in search(expr, cache, log)}
        if set(current) & set(notices):
            raise RuntimeError("PMID repeated across windows")
        if any(not start.isoformat() <= r["date"] <= end.isoformat() for r in current.values()):
            raise RuntimeError("Out-of-range first publication date")
        notices.update(current)
        print(start, end, len(current), file=sys.stderr, flush=True)
        windows.append({"query": expr, "notices": len(current)})
    targets = sorted(
        {
            str(r["id"])
            for n in notices.values()
            for r in n["relations"]
            if r["source"] == "MED" and r["type"] == "Erratum for" and str(r["id"]).isdigit()
        }
    )
    for i in range(0, len(targets), 48):
        batch = targets[i : i + 48]
        expr = "SRC:MED AND (" + " OR ".join("EXT_ID:" + k for k in batch) + ")"
        part = {r["pmid"]: r for r in search(expr, cache, log)}
        if set(part) - set(batch):
            raise RuntimeError("Unexpected PMID")
        articles.update(part)
        print(f"{len(articles)}/{len(targets)} MED targets", file=sys.stderr, flush=True)
    ids = {doi(r["doi"]) for r in [*notices.values(), *articles.values()]} - {""}
    records = grouped(ids, cache)
    times = [r["time"] for r in log + list(records.values())]
    return {
        "schema": 1,
        "meta": {
            "query": f"Europe PMC MED, Published Erratum, days {first_day}–{last_day} of each month in {year} (FIRST_PDATE)",
            "n_notices": len(notices),
            "retrieved_utc": max(times),
            "first_utc": min(times),
            "windows": windows,
        },
        "requests": log,
        "notices": notices,
        "articles": articles,
        "crossref": records,
    }
