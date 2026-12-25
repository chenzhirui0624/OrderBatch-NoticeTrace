"""Import coded research mentions and compare them with saved anchor observations.

A coded research link can be indirect. Its recorded presence is independent of
the current page, the occurrence of a DOI resolver link, or index availability.
Only explicit DOI keys go into origins.txt. This module performs no requests.
"""

import csv
import re
from collections import Counter, defaultdict
from pathlib import Path

from .collect import doi
from .desk import KEYS, _day, queue
from .intake import intake
from .review import safe_url

REQUIRED = ("item_id", "item_url", "identifier", "mentioned", "linked")
AUDIT = (
    *REQUIRED,
    "outlet",
    "published",
    "article_doi",
    "eligibility",
    "page_state",
    "resolver",
    "path_review",
    "path_hosts",
    "candidates",
    "index_notes",
)
EXTRA = ("page_id", "item_url", "article_doi", "scope")


def read_codings(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        parser = csv.DictReader(f)
        fields = parser.fieldnames or []
        if len(set(fields)) != len(fields) or not set(REQUIRED).issubset(fields):
            raise ValueError("Expected unique columns including " + ", ".join(REQUIRED))
        for row in parser:
            if None in row or None in row.values():
                raise ValueError(f"Incomplete row or extra cell on line {parser.line_num}")
            yield {key: val.strip() for key, val in row.items()}


def _eligibility(row):
    raw = row["identifier"]
    if row["mentioned"] == "0":
        if raw or row["linked"]:
            raise ValueError("Clear identifier and linked on a no-mention row")
        return "no_mention", ""
    if row["mentioned"] != "1" or row["linked"] not in ("0", "1", ""):
        raise ValueError("Use 1 or 0 for mentioned and linked. Blank linked is unknown.")
    if not raw:
        return "no_identifier", ""
    key = doi(raw)
    if not key or '"' in key or "\\" in key:
        return "unsupported", ""
    return "doi", key


def _prepare(path):
    observations = []
    items = []
    stories = {}
    ids = set()
    for row in read_codings(path):
        key = row["item_id"]
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,95}", key) or key in ids:
            raise ValueError("Use unique item IDs beginning with an ASCII letter or number")
        ids.add(key)
        url = safe_url(row["item_url"])
        when = _day(row.get("published", ""))
        outlet = row.get("outlet", "")
        status, article = _eligibility(row)
        stamp = (when, outlet, row["mentioned"])
        if url in stories and (stories[url] != stamp or status == "no_mention"):
            raise ValueError("Inconsistent story metadata or repeated no-mention row")
        stories[url] = stamp
        observations.append(
            {
                **{k: row[k] for k in REQUIRED},
                "published": when,
                "outlet": outlet,
                "article_doi": article,
                "eligibility": status,
            }
        )
        if article:
            source = {k: row.get(k, "") for k in KEYS}
            source["article_doi"] = article
            if not source["locator"]:
                source["locator"] = "Coded mention " + key
            items.append(source)
    if not observations:
        raise ValueError("No coded stories")
    return observations, items


def scope_rows(rows):
    def summary(records):
        return {
            "rows": len(records),
            "pages": len({r["item_url"] for r in records}),
            "articles": len({r["article_doi"] for r in records} - {""}),
            "page_article_pairs": len(
                {(r["item_url"], r["article_doi"]) for r in records if r["article_doi"]}
            ),
            "with_candidates": sum(int(r["candidates"] or "0") > 0 for r in records),
            "resolver": dict(Counter(r["resolver"] for r in records)),
        }

    links = defaultdict(list)
    for row in rows:
        if row["mentioned"] == "1":
            links[{"0": "absent", "1": "present", "": "unknown"}[row["linked"]]].append(row)
    return {"all": summary(rows), "by_link": {k: summary(v) for k, v in links.items()}}


def _review_paths(pages, states, coded):
    # Keep the observed value. A slash is legal in a DOI. It is never silently removed.
    proposals = defaultdict(set)
    if pages is None:
        return proposals
    for rec in pages["pages"]:
        url = rec["item_url"]
        if states[url] != "included":
            continue
        paths = rec.get("path_hints", [])
        if not isinstance(paths, list):
            raise ValueError("Expected a path hint list")
        for pair in paths:
            if (
                not isinstance(pair, list)
                or len(pair) != 2
                or not all(isinstance(x, str) for x in pair)
                or not re.fullmatch(r"[a-z0-9._-]+", pair[0])
                or pair[0] in ("doi.org", "dx.doi.org")
                or not pair[1]
                or doi(pair[1]) != pair[1]
            ):
                raise ValueError("Invalid path hint")
        links = [(host, d, "path") for host, d in paths] + [
            ("doi.org", d, "resolver") for d in rec["links"]
        ]
        for host, d, kind in links:
            exact = (url, d)
            if exact in coded and kind == "path":
                proposals[exact].add(("path_exact", host))
            if d.endswith("/") and (url, d[:-1]) in coded:
                label = "ambiguous" if exact in coded else kind + "_slash"
                proposals[(url, d[:-1])].add((label, host))
    return proposals


def coverage(path, pages=None, snapshot=None):
    rows, items = _prepare(path)
    files, observed, _, _ = intake(pages) if pages is not None else ([], [], [], {})
    states = {p["item_url"]: p["status"] for p in files}
    ids = {p["item_url"]: p["page_id"] for p in files}
    pairs = {(x["item_url"], x["article_doi"]) for x in observed}
    coded = {(r["item_url"], r["article_doi"]) for r in items}
    urls = {r["item_url"] for r in rows}
    extras = [
        {
            "page_id": ids[u],
            "item_url": u,
            "article_doi": d,
            "scope": "coded_page" if u in urls else "other_page",
        }
        for u, d in sorted(pairs - coded)
    ]
    hints = _review_paths(pages, states, coded)
    grouped = defaultdict(list)
    targets = queue(snapshot, items) if snapshot is not None else []
    for entry in targets:
        grouped[entry["item_id"]].append(entry)
    for r in rows:
        u, d = r["item_url"], r["article_doi"]
        state = states.get(u, "not_supplied")
        if not d:
            found = "no_doi"
        elif state != "included":
            found = "unobserved"
        else:
            found = "observed" if (u, d) in pairs else "not_seen"
        matched = grouped[r["item_id"]]
        r.update(
            page_state=state,
            resolver=found,
            path_review=";".join(sorted({mode for mode, host in hints[u, d]})),
            path_hosts=";".join(sorted({host for mode, host in hints[u, d]})),
            candidates=str(sum(bool(x["notice_doi"]) for x in matched)) if matched else "",
            index_notes=matched[0]["lookup_notes"] if matched else "",
        )
    stats = {
        "snapshot_supplied": snapshot is not None,
        "eligibility": dict(Counter(r["eligibility"] for r in rows)),
        "html_pages": len(files),
        "rows_with_path_hints": sum(bool(r["path_review"]) for r in rows),
        "observed_only_pairs": len(extras),
        **scope_rows(rows),
    }
    if snapshot is None:
        for group in [stats["all"], *stats["by_link"].values()]:
            group["with_candidates"] = None
    return rows, items, extras, targets, stats
