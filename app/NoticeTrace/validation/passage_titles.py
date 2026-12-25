"""Optional fresh acquisition of Crossref title metadata. Sends DOI strings only."""

import argparse
import json
import time
from collections import Counter
from pathlib import Path
from urllib.parse import quote, urlencode

from noticetrace.collect import CROSSREF, doi, get


def title_of(item):
    titles = item.get("title")
    if isinstance(titles, list) and titles and isinstance(titles[0], str):
        return titles[0].strip()
    return ""


def collect(keys, cache):
    if not keys or keys != sorted({doi(k) for k in keys}) or "" in keys:
        raise ValueError("Supply sorted unique normalized DOIs")
    cache.mkdir(exist_ok=True, parents=True)
    log = []
    rows = {}

    def query(batch, single=False):
        if single:
            url = CROSSREF + quote(batch[0], safe="/")
        else:
            opts = dict(
                filter=",".join("doi:" + v for v in batch), rows=len(batch), select="DOI,title"
            )
            url = CROSSREF[:-1] + "?" + urlencode(opts)
        time.sleep(0.65)
        reply = get(url, cache)
        log.append({k: v for k, v in reply.items() if k != "data"})
        message = reply["data"].get("message", {})
        if reply["status"] in (401, 403, 429):
            raise ValueError("Stop. Check service access or rate limit.")
        if reply["status"] == 200 and isinstance(message, dict):
            items = [message] if single else message.get("items", [])
            counts = Counter(doi(r.get("DOI")) for r in items)
            for item in items:
                k = doi(item.get("DOI"))
                if k in batch and counts[k] == 1:
                    rows[k] = {"request": len(log) - 1, "title": title_of(item)}
        for k in batch:
            if k not in rows:
                if single:
                    rows[k] = {"request": len(log) - 1, "title": ""}
                else:
                    query([k], True)

    pending = []
    for k in keys:
        if "," in k or len(k) > 90:
            query([k], True)
            continue
        pending.append(k)
        if len(pending) >= 32 or sum(map(len, pending)) > 1100:
            query(pending)
            pending = []
    if pending:
        query(pending)
    return {"provider": "Crossref", "requests": log, "articles": rows}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("origins", type=Path)
    p.add_argument("--cache", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    if a.out.exists():
        raise ValueError("Choose a fresh output file.")
    result = collect(a.origins.read_text(encoding="utf-8").splitlines(), a.cache)
    with a.out.open("x", encoding="utf-8") as f:
        f.write(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n")
    print(
        len(result["articles"]),
        "queried,",
        sum(bool(r["title"]) for r in result["articles"].values()),
        "titled",
    )
    print(Counter(r["status"] for r in result["requests"]))
