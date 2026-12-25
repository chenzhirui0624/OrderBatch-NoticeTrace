"""Acquire separate NCBI and Crossref projections for a newly sampled set of known pairs.
Supply an explicitly chosen working directory, never the saved observations.
"""

import argparse
import json
import time
from hashlib import sha256
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from pubmed_check import query
from status_frame import EX, GROUPS, frame, load, save
from status_input import pubmed_xml

from noticetrace.batch import grouped
from noticetrace.collect import now


def fetch_pids(rows, cache):
    keys = sorted({r[k] for r in rows for k in ("article_pmid", "notice_pmid")})
    queries = []
    entries = {}
    for i in range(0, len(keys), 65):
        selection = keys[i : i + 65]
        url = query(selection)
        saved = cache / (sha256(url.encode()).hexdigest() + ".pubmed")
        if not saved.exists():
            for attempt in range(3):
                time.sleep(1.4 * 2**attempt)
                try:
                    req = Request(
                        url, headers={"User-Agent": "NoticeTrace/0.5.0 (metadata validation)"}
                    )
                    with urlopen(req, timeout=65) as response:
                        raw = response.read()
                    break
                except OSError as e:
                    if (
                        attempt == 2
                        or isinstance(e, HTTPError)
                        and e.code not in (408, 429, 500, 502, 503, 504)
                    ):
                        raise
                    if isinstance(e, HTTPError) and str(e.headers.get("Retry-After", "")).isdigit():
                        time.sleep(int(e.headers["Retry-After"]))
            captured = dict(
                url=url,
                retrieved_utc=now(),
                sha256=sha256(raw).hexdigest(),
                records=pubmed_xml(raw),
            )
            save(saved, captured)
        else:
            captured = load(saved)
        if captured["url"] != url or set(captured["records"]) - set(selection):
            raise ValueError("Unexpected PubMed record")
        entries.update(captured["records"])
        queries.append({k: v for k, v in captured.items() if k != "records"})
        print("PubMed", len(entries), len(keys), flush=True)
    return dict(requests=queries, records=entries, missing=sorted(set(keys) - set(entries)))


def snapshot(rows, folder, cache):
    ids = sorted({r[k] for r in rows for k in ("article_doi", "notice_doi")})
    cr = grouped(ids, cache)
    by_pmid = load(folder / "targets.json")["records"]
    observed = []
    notices = {}
    for group in GROUPS:
        q = load(folder / (group + ".json"))
        observed.extend(r["time"] for r in q["requests"])
        notices.update({r["pmid"]: r for r in q["records"]})
    observed.extend(r["time"] for r in load(folder / "targets.json")["requests"])
    observed.extend(r["time"] for r in cr.values())
    med = {}
    for row in rows:
        for key, source in [("article_pmid", by_pmid), ("notice_pmid", notices)]:
            k = row[key]
            if med.setdefault(k, source[k]) != source[k]:
                raise ValueError("Conflicting PMID")
    pairs = sorted([r["article_doi"], r["notice_doi"]] for r in rows)
    return dict(
        schema=1,
        meta=dict(
            mode="pairs",
            query="Selected Q3 2026 MED records with known paper and notice identifiers. See docs/status-extension.md",
            n_notices=len({n for a, n in pairs}),
            first_utc=min(observed),
            retrieved_utc=max(observed),
        ),
        med=med,
        crossref=cr,
        pairs=pairs,
        requests=[],
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--online", required=True, choices=["pubmed", "crossref"])
    p.add_argument("--folder", type=Path, required=True)
    p.add_argument("--cache", type=Path, required=True)
    a = p.parse_args()
    if a.folder.resolve() == (EX / "status_frame").resolve():
        p.error("Use a fresh copy of the selected frame")
    a.cache.mkdir(exist_ok=True, parents=True)
    rows, counts = frame(a.folder)
    if not rows or len(rows) > 600:
        raise ValueError("Unexpected sample size")
    print(len(rows), json.dumps(counts), flush=True)
    if a.online == "pubmed":
        save(a.folder / "pubmed.json", fetch_pids(rows, a.cache))
    else:
        save(a.folder / "known.json", snapshot(rows, a.folder, a.cache))


if __name__ == "__main__":
    main()
