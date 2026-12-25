"""Measure just explicit leading status words. The resulting file contains no article titles.
Reuse an existing local request cache, or pass --online for serial Crossref requests.
"""

import argparse
import hashlib
import json
import re
import time
from html import unescape
from pathlib import Path
from urllib.parse import quote, urlencode

from status_input import SOURCE, load

from noticetrace.audit import audit
from noticetrace.collect import doi, get

PREFIX = re.compile(
    r"^(?:retraction|retracted|(?:editorial )?expression of concern|withdrawal|withdrawn)\b"
)


def leading(titles):
    if not titles or not any(str(q or "").strip() for q in titles):
        return "no_title"
    if len(titles) != 1:
        return "several_titles"
    x = unescape(re.sub("<[^>]+>", " ", titles[0])).casefold()
    normalized = re.sub(r"[\W_]+", " ", x).strip()
    hit = PREFIX.match(normalized)
    return hit[0] if hit else "other"


def batches(ids):
    q = []
    for n in ids:
        if "," in n or len(n) > 80:
            yield [n]
            continue
        q.append(n)
        if len(q) >= 35 or sum(map(len, q)) > 1100:
            yield q
            q = []
    if q:
        yield q


def query(block):
    if len(block) == 1:
        return "https://api.crossref.org/works/" + quote(block[0], safe="/")
    return "https://api.crossref.org/works?" + urlencode(
        {"filter": ",".join("doi:" + n for n in block), "rows": len(block), "select": "DOI,title"}
    )


def measure(cache, online, extension=False):
    records = load(SOURCE)
    ids = sorted({r["notice_doi"] for r in audit(records)[0] if r["cr_article"] == "match"})
    if extension:
        separate = load(SOURCE.parent.parent / "status_frame" / "known.json")
        ids = sorted({p[1] for p in separate["pairs"]})
        if len(ids) != 595:
            raise ValueError("Unexpected status sample")
    elif len(ids) != 3397:
        raise ValueError("Unexpected visibility sample")
    requests = []
    values = {}
    mismatched = {}

    def read(block):
        u = query(block)
        p = cache / (hashlib.sha256(u.encode()).hexdigest() + ".json")
        if not p.exists():
            if not online:
                raise ValueError("Local cache missing a query")
            time.sleep(0.87)
        res = get(u, cache)
        requests.append({k: v for k, v in res.items() if k != "data"})
        if res["status"] != 200:
            return
        t = res["data"]["message"]
        for row in t["items"] if len(block) > 1 else [t]:
            n = doi(row["DOI"])
            if n not in block:
                if len(block) == 1:
                    mismatched[block[0]] = dict(returned=n, request=len(requests) - 1)
                continue
            if n in values:
                raise ValueError("Non-unique DOI in response")
            title = row.get("title", [])
            values[n] = dict(prefix=leading(title), request=len(requests) - 1)

    for block in batches(ids):
        read(block)
    for n in ids:
        if n not in values:
            read([n])
    return dict(
        requests=requests,
        values=values,
        mismatched=mismatched,
        missing=sorted(set(ids) - set(values)),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cache", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--online", action="store_true")
    p.add_argument("--extension", action="store_true", help="Read the later 595 known pairs")
    a = p.parse_args()
    if a.online:
        a.cache.mkdir(exist_ok=True, parents=True)
    if a.out.exists():
        p.error("Choose an unused output name")
    v = measure(a.cache, a.online, a.extension)
    with a.out.open("x", encoding="utf-8") as f:
        f.write(json.dumps(v, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n")
    print(len(v["values"]), len(v["missing"]))
