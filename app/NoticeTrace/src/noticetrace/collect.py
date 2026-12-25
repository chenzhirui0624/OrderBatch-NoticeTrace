"""Low-rate acquisition and minimal projection of public bibliographic metadata."""

import json
import re
import sys
import time
from datetime import date, datetime, timezone
from hashlib import sha256
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, unquote, urlencode, urlsplit
from urllib.request import Request, urlopen

EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/search?"
CROSSREF = "https://api.crossref.org/works/"


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def doi(value):
    """Decode URL paths once. Bare DOI suffix punctuation remains significant."""
    if not isinstance(value, str):
        return ""
    value = value.strip()
    if re.match(r"^https?://(?:dx\.)?doi\.org/", value, flags=re.I):
        try:
            value = unquote(urlsplit(value).path[1:], errors="strict")
        except ValueError:
            return ""
    value = re.sub(r"^(?:info:doi/|doi:\s*)", "", value, flags=re.I).lower()
    if {".", ".."}.intersection(value.split("/")):
        return ""
    return value if re.fullmatch(r"10\.[0-9]{4,9}/[^\s\x00-\x1f\x7f]+", value) else ""


def get(url, cache):
    dest = cache / (sha256(url.encode()).hexdigest() + ".json")
    if dest.exists():
        saved = json.loads(dest.read_text(encoding="utf-8"))
        if saved.get("url") != url:
            raise ValueError("Cached URL does not match the request")
        return saved
    for attempt in range(4):
        time.sleep(0.45)
        delay = 2 ** (attempt + 1)
        try:
            request = Request(
                url,
                headers={
                    "User-Agent": "NoticeTrace/0.5.0 (research metadata audit)",
                    "Accept": "application/json",
                },
            )
            with urlopen(request, timeout=35) as response:
                raw = response.read()
                status = response.status
            result = {
                "url": url,
                "time": now(),
                "status": status,
                "sha256": sha256(raw).hexdigest(),
                "data": json.loads(raw),
            }
            tmp = dest.with_suffix(".tmp")
            tmp.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
            tmp.replace(dest)
            return result
        except HTTPError as exc:
            status = exc.code
            if status not in (429, 408, 500, 502, 503, 504):
                break
            retry = exc.headers.get("Retry-After", "")
            if retry.isdigit():
                delay = max(delay, int(retry))
        except (URLError, TimeoutError, OSError, ValueError):
            status = 0
        if attempt < 3:
            time.sleep(delay)
    return {"url": url, "time": now(), "status": status, "data": {}}


def search(query, cache, log):
    cursor, seen, pmids, expected = "*", set(), set(), None
    while cursor:
        if cursor in seen:
            raise RuntimeError("Repeated Europe PMC cursor")
        seen.add(cursor)
        url = EPMC + urlencode(
            dict(query=query, resultType="core", format="json", pageSize=250, cursorMark=cursor)
        )
        res = get(url, cache)
        log.append({k: v for k, v in res.items() if k != "data"})
        data = res["data"]
        if (
            res["status"] != 200
            or not isinstance(data, dict)
            or data.get("error")
            or "hitCount" not in data
            or not isinstance(data.get("resultList"), dict)
        ):
            raise RuntimeError("Europe PMC query incomplete. Check network and query, then retry.")
        if expected is None:
            expected = int(data["hitCount"])
        if int(data["hitCount"]) != expected:
            raise RuntimeError("Europe PMC result count changed during pagination")
        items = data["resultList"].get("result", [])
        if not isinstance(items, list) or not all(isinstance(i, dict) for i in items):
            raise RuntimeError("Invalid Europe PMC result list")
        log[-1].update(hit_count=expected, page_records=len(items))
        for item in items:
            if item.get("source") != "MED" or not item.get("pmid"):
                raise ValueError("Expected Europe PMC MED records with a PMID")
            if not str(item["pmid"]).isascii() or not str(item["pmid"]).isdigit():
                raise ValueError("Invalid PMID in search result")
            item["pmid"] = str(item["pmid"])
            relations = item.get("commentCorrectionList", {})
            if (
                not isinstance(relations, dict)
                or not isinstance(relations.get("commentCorrection", []), list)
                or not all(
                    isinstance(r, dict) and r.get("type")
                    for r in relations.get("commentCorrection", [])
                )
            ):
                raise ValueError("Malformed Europe PMC correction list")
            info = item.get("journalInfo") or {}
            if not isinstance(info, dict) or not isinstance(info.get("journal") or {}, dict):
                raise ValueError("Malformed journal metadata")
            if not isinstance(item.get("doi") or "", str) or not isinstance(
                item.get("firstPublicationDate") or "", str
            ):
                raise ValueError("Expected DOI and date strings")
            if item["pmid"] in pmids:
                raise RuntimeError("Duplicate PMID across Europe PMC results")
            pmids.add(item["pmid"])
            yield {
                "pmid": item["pmid"],
                "doi": item.get("doi") or "",
                "journal": (info.get("journal") or {}).get("medlineAbbreviation") or "",
                "date": item.get("firstPublicationDate") or "",
                "relations": [
                    {
                        "type": r.get("type", ""),
                        "id": r.get("id", ""),
                        "source": r.get("source", ""),
                    }
                    for r in item.get("commentCorrectionList", {}).get("commentCorrection", [])
                ],
            }
        if not items or len(pmids) == expected:
            break
        cursor = data.get("nextCursorMark")
    if len(pmids) != expected:
        raise RuntimeError("Incomplete Europe PMC result set")


def crossref(identifier, cache):
    response = get(CROSSREF + quote(identifier, safe="/"), cache)
    record = {k: v for k, v in response.items() if k != "data"}
    data = response.get("data")
    message = data.get("message") if isinstance(data, dict) else None
    if (
        response["status"] == 200
        and isinstance(message, dict)
        and doi(message.get("DOI")) == identifier
    ):
        if any(
            not isinstance(message.get(k, []), list)
            or not all(isinstance(r, dict) for r in message.get(k, []))
            for k in ("update-to", "updated-by")
        ):
            return record
        record["DOI"] = message["DOI"]
        for key in ("update-to", "updated-by"):
            record[key] = [
                {k: rel.get(k, "") for k in ("DOI", "type", "source")}
                for rel in message.get(key, [])
            ]
    return record


def collect(start, end, cache):
    start, end = date.fromisoformat(start).isoformat(), date.fromisoformat(end).isoformat()
    if start > end:
        raise ValueError("Start after end")
    cache = Path(cache)
    cache.mkdir(parents=True, exist_ok=True)
    query = f'PUB_TYPE:"Published Erratum" AND FIRST_PDATE:[{start} TO {end}] AND SRC:MED'
    log = []
    notices = {r["pmid"]: r for r in search(query, cache, log)}
    if any(not start <= r["date"] <= end for r in notices.values()):
        raise RuntimeError("Out-of-range first publication date")
    print(f"{len(notices)} MED notices", file=sys.stderr, flush=True)
    targets = sorted(
        {
            str(rel["id"])
            for n in notices.values()
            for rel in n["relations"]
            if rel["type"] == "Erratum for" and rel["source"] == "MED" and str(rel["id"]).isdigit()
        }
    )
    articles = {}
    for i in range(0, len(targets), 35):
        expr = "SRC:MED AND (" + " OR ".join("EXT_ID:" + k for k in targets[i : i + 35]) + ")"
        articles.update({r["pmid"]: r for r in search(expr, cache, log)})
    if set(articles) - set(targets):
        raise RuntimeError("Unexpected MED search result")
    identifiers = sorted({doi(r["doi"]) for r in [*notices.values(), *articles.values()]} - {""})
    print(
        f"{len(targets)} target PMIDs, {len(articles)} returned. {len(identifiers)} DOIs",
        file=sys.stderr,
        flush=True,
    )
    cr = {}
    for i, key in enumerate(identifiers, 1):
        cr[key] = crossref(key, cache)
        if i % 10 == 0 or cr[key]["status"] != 200:
            print(
                f"Crossref {i}/{len(identifiers)} status {cr[key]['status']}",
                file=sys.stderr,
                flush=True,
            )
    times = [r["time"] for r in log + list(cr.values())]
    return {
        "schema": 1,
        "meta": {
            "query": query,
            "n_notices": len(notices),
            "retrieved_utc": max(times),
            "first_utc": min(times),
        },
        "requests": log,
        "notices": notices,
        "articles": articles,
        "crossref": cr,
    }


def read_pairs(path):
    """Load an explicit research frame. Extra columns are never sent to services."""
    import csv

    pairs = set()
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not {"article_doi", "notice_doi"}.issubset(reader.fieldnames or []) or len(
            set(reader.fieldnames)
        ) != len(reader.fieldnames):
            raise ValueError("Expected article_doi and notice_doi columns")
        if "assessment" in reader.fieldnames:
            raise ValueError(
                "Inspect the assessments and prepare a separate list of confirmed reference pairs"
            )
        for row in reader:
            if None in row:
                raise ValueError(f"Unexpected cell on line {reader.line_num}")
            a, n = doi(row["article_doi"]), doi(row["notice_doi"])
            if not a or not n or a == n or any(c in a + n for c in ('"', "\\")):
                raise ValueError(
                    f"Invalid, self-linked or unsupported DOI pair on line {reader.line_num}"
                )
            pairs.add((a, n))
    if not pairs:
        raise ValueError("No DOI pairs")
    return sorted(pairs)


def collect_pairs(path, cache, label="User-supplied DOI pairs"):
    pairs = read_pairs(path)
    cache = Path(cache)
    cache.mkdir(parents=True, exist_ok=True)
    ids = sorted({d for pair in pairs for d in pair})
    log, med, cr = [], {}, {}
    for i in range(0, len(ids), 16):
        batch = ids[i : i + 16]
        expr = "SRC:MED AND (" + " OR ".join('DOI:"' + d + '"' for d in batch) + ")"
        for item in search(expr, cache, log):
            if doi(item["doi"]) in batch:
                med[item["pmid"]] = item
    print(f"{len(med)} MED records for {len(ids)} DOIs", file=sys.stderr, flush=True)
    for i, key in enumerate(ids, 1):
        cr[key] = crossref(key, cache)
        if i % 10 == 0 or cr[key]["status"] != 200:
            print(
                f"Crossref {i}/{len(ids)} status {cr[key]['status']}", file=sys.stderr, flush=True
            )
    times = [r["time"] for r in log + list(cr.values())]
    return {
        "schema": 1,
        "meta": {
            "query": label,
            "mode": "pairs",
            "n_notices": len({p[1] for p in pairs}),
            "retrieved_utc": max(times),
            "first_utc": min(times),
        },
        "requests": log,
        "med": med,
        "pairs": pairs,
        "crossref": cr,
    }
