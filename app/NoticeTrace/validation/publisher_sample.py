"""Select 2025 PLOS and eLife corrections without consulting either discovery index.

Optional live acquisition. No complete article XML or response cache is distributed.
Only publisher identifiers, dates, URL and relation metadata are retained.
"""

import argparse
import json
import re
import time
from collections import defaultdict
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

SLUGS = dict(
    pbio="plosbiology",
    pcbi="ploscompbiol",
    pclm="climate",
    pcsy="complexsystems",
    pdig="digitalhealth",
    pgen="plosgenetics",
    pgph="globalpublichealth",
    pmed="plosmedicine",
    pmen="mentalhealth",
    pntd="plosntds",
    pone="plosone",
    ppat="plospathogens",
    pstr="sustainabilitytransformation",
    pwat="water",
)
SOLR = 'doc_type:full AND article_type:"Correction" AND publication_date:[2025-01-01T00:00:00Z TO 2025-12-31T23:59:59Z]'
ELIFE = "https://api.elifesciences.org/search?type%5B%5D=correction&per-page=100&page=1&start-date=2025-01-01&end-date=2025-12-31"
HREF = "{http://www.w3.org/1999/xlink}href"


def select(catalogue):
    groups = defaultdict(list)
    seen = set()
    for row in catalogue:
        key = row["notice_doi"]
        if key in seen or not row["date"].startswith("2025-"):
            raise ValueError("Unexpected catalogue row")
        seen.add(key)
        groups[row["journal"]].append(row)
    selected = []
    for group in sorted(groups):
        rows = sorted(groups[group], key=lambda r: sha256(r["notice_doi"].encode()).digest())
        selected.extend(rows if group == "elife" else rows[:5])
    return selected


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def fetch(url, directory):
    token = sha256(url.encode()).hexdigest()
    dest, meta = directory / (token + ".raw"), directory / (token + ".json")
    if dest.exists() and meta.exists():
        info = json.loads(meta.read_text(encoding="utf-8"))
        raw = dest.read_bytes()
        if info["url"] != url or info["sha256"] != sha256(raw).hexdigest():
            raise ValueError("Inconsistent download cache")
        return raw, info
    last = 0
    for attempt in range(3):
        time.sleep(1.7 + 3 * attempt)
        try:
            with urlopen(
                Request(
                    url, headers={"User-Agent": "NoticeTrace/0.5.0 (scholarly metadata research)"}
                ),
                timeout=30,
            ) as response:
                raw = response.read()
                info = dict(
                    url=url, time=stamp(), status=response.status, sha256=sha256(raw).hexdigest()
                )
                dest.write_bytes(raw)
                meta.write_text(json.dumps(info), encoding="utf-8")
                return raw, info
        except HTTPError as e:
            last = e.code
            if last not in {408, 429, 500, 502, 503, 504}:
                break
            retry = e.headers.get("Retry-After", "")
            if retry.isdigit():
                time.sleep(int(retry))
        except OSError:
            last = 0
    return b"", dict(url=url, time=stamp(), status=last)


def catalog(cache):
    logs, entries = [], []
    start = 0
    while True:
        args = dict(
            q=SOLR,
            fl="id,journal,article_type,publication_date",
            rows=1000,
            wt="json",
            sort="id asc",
        )
        if start:
            args["start"] = start
        raw, meta = fetch("https://api.plos.org/search?" + urlencode(args), cache)
        page = json.loads(raw)["response"]
        if (
            page["start"] != start
            or not page["docs"]
            or (start and page["numFound"] != logs[0]["total"])
        ):
            raise ValueError("Inconsistent PLOS pagination")
        logs.append({**meta, "total": page["numFound"], "count": len(page["docs"])})
        for d in page["docs"]:
            if d["article_type"] != "Correction":
                raise ValueError("Unexpected PLOS document")
            key = d["id"].lower()
            group = key.split(".")[2]
            if group not in SLUGS:
                raise ValueError("Check the new PLOS journal route")
            entries.append(dict(notice_doi=key, journal=group, date=d["publication_date"][:10]))
        start += len(page["docs"])
        if start == page["numFound"]:
            break
    raw, meta = fetch(ELIFE, cache)
    elife = json.loads(raw)
    if len(elife["items"]) != elife["total"]:
        raise ValueError("eLife pagination required")
    logs.append({**meta, "total": elife["total"], "count": len(elife["items"])})
    for d in elife["items"]:
        if d["type"] != "correction" or d["doi"].lower() != "10.7554/elife." + d["id"]:
            raise ValueError("Unexpected eLife item")
        entries.append(
            dict(
                notice_doi=d["doi"].lower(),
                journal="elife",
                date=d["published"][:10],
                version=int(d["version"]),
            )
        )
    return logs, entries


def source(r):
    key = r["notice_doi"]
    if r["journal"] == "elife":
        k = key.split(".")[-1]
        return f"https://cdn.elifesciences.org/articles/{k}/elife-{k}-v{r['version']}.xml"
    return f"https://journals.plos.org/{SLUGS[r['journal']]}/article/file?id={key}&type=manuscript"


def extract(xml, expected):
    if not xml:
        return dict(state="unavailable", targets=[])
    try:
        article = ET.fromstring(xml)
    except ET.ParseError:
        return dict(state="parse_error", targets=[])
    own = [
        x.text.strip().lower()
        for x in article.findall("./front/article-meta/article-id[@pub-id-type='doi']")
        if x.text
    ]
    if article.get("article-type") != "correction" or own != [expected]:
        return dict(state="identity_check_failed", targets=[])
    nodes = article.findall(
        "./front/article-meta/related-article[@related-article-type='corrected-article']"
    )
    refs = [x.get(HREF, "") for x in nodes]
    targets = set()
    for ref in refs:
        key = re.sub(r"^(?:info:doi/|https?://(?:dx\.)?doi\.org/|doi:\s*)", "", ref.strip().lower())
        if key != expected and re.fullmatch(r"10\.\d{4,9}/\S+", key):
            targets.add(key)
    return dict(
        state="included" if targets else "no_doi_relation", targets=sorted(targets), hrefs=refs
    )


def collect(cache, out):
    if out.exists():
        raise ValueError("Choose a new output file")
    cache.mkdir(parents=True, exist_ok=True)
    logs, rows = catalog(cache)
    chosen = select(rows)
    observations = []
    for i, r in enumerate(chosen, 1):
        raw, info = fetch(source(r), cache)
        item = {**r, **info, **extract(raw, r["notice_doi"])}
        print(
            i, len(chosen), r["journal"], r["notice_doi"], item["status"], item["state"], flush=True
        )
        observations.append(item)
    data = dict(requests=logs, catalogue=rows, observations=observations)
    with out.open("x", encoding="utf-8") as f:
        json.dump(data, f, indent=2, sort_keys=True)
        f.write("\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cache", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    collect(a.cache, a.out)
