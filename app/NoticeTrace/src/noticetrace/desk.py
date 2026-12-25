"""Offline link from a publication or a specific passage to a candidate correction."""

import csv
import json
from collections import Counter, defaultdict
from datetime import date
from hashlib import sha256
from pathlib import Path

from .audit import audit
from .collect import doi
from .compare import other_updates
from .evaluate import checked_routes, orphan_links
from .flags import notes as status_notes
from .review import safe_url

KEYS = ("item_id", "outlet", "published", "locator", "locator_zh", "item_url", "article_doi")
COLUMNS = (
    *KEYS,
    "notice_doi",
    "route",
    "evidence",
    "event_date",
    "publisher_date",
    "med_date",
    "date_state",
    "notice_minus_item_days",
    "change_note",
    "change_note_zh",
    "source_url",
    "crossref_pair",
    "lookup_notes",
    "other_types",
    "review_flags",
)


def _read(path, fields):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        parser = csv.DictReader(stream)
        names = parser.fieldnames or []
        if len(set(names)) != len(names) or not set(fields).issubset(names):
            raise ValueError("Expected unique columns including " + ", ".join(fields))
        for row in parser:
            if None in row or any(not (row.get(k) or "").strip() for k in fields):
                raise ValueError(f"Missing field or extra cell on line {parser.line_num}")
            yield {k: (v or "").strip() for k, v in row.items()}


def _day(value):
    if value and date.fromisoformat(value).isoformat() != value:
        raise ValueError("Use complete YYYY-MM-DD dates")
    return value


def _article(value):
    a = doi(value)
    if not a or '"' in a or "\\" in a:
        raise ValueError("Invalid or unsupported DOI")
    return a


def sources(path):
    result = []
    seen = set()
    for item in _read(path, ("item_id", "article_doi", "locator")):
        row = {k: item.get(k, "") for k in KEYS}
        row["article_doi"] = _article(row["article_doi"])
        if row["item_id"] in seen:
            raise ValueError("Use one unique item_id for each source or claim")
        seen.add(row["item_id"])
        _day(row["published"])
        if row["item_url"]:
            safe_url(row["item_url"])
        result.append(row)
    if not result:
        raise ValueError("Empty desk file")
    return result


def origins(path, out):
    # Validate the entire input before writing only the unique DOI keys.
    ids = sorted({v["article_doi"] for v in sources(path)})
    with Path(out).open("x", encoding="utf-8") as f:
        f.writelines(a + "\n" for a in ids)


def _events(path, articles):
    result = {}
    if path is None:
        return result
    for r in _read(path, ("article_doi", "notice_doi")):
        if "assessment" in r:
            raise ValueError(
                "Raw inspections are not desk evidence. Export reviewed links with leads --for-desk."
            )
        key = (_article(r["article_doi"]), _article(r["notice_doi"]))
        if key[0] == key[1] or key in result:
            raise ValueError("Repeated or self-referential local pair")
        if key[0] not in articles:
            raise ValueError("Local pair does not correspond to a supplied item")
        for k in ("notice_date", "event_date"):
            _day(r.get(k, ""))
        if r.get("source_url"):
            safe_url(r["source_url"])
        result[key] = r
    return result


def _dates(reported, publisher, med):
    if med and publisher and med != publisher:
        return "conflict", ""
    notice = publisher or med
    if not notice or not reported:
        return "unknown", ""
    diff = (date.fromisoformat(notice) - date.fromisoformat(reported)).days
    return ("after" if diff > 0 else "before" if diff < 0 else "same_day"), str(diff)


def queue(snapshot, items, event_path=None):
    seeds, routes = checked_routes(snapshot)
    articles = {i["article_doi"] for i in items}
    if articles - set(seeds):
        raise ValueError(
            "An article was never queried. Rebuild the follow snapshot with every source DOI."
        )
    evidence = _events(event_path, articles)
    matched = {(r["article_doi"], r["notice_doi"]): r for r in audit(snapshot)[0]}
    flags = status_notes(snapshot, matched.values())
    notices = defaultdict(set)
    for a, n in set(routes) | set(evidence):
        notices[a].add(n)
    excluded = defaultdict(set)
    for rec in other_updates(snapshot):
        excluded[rec["article_doi"]].add(rec["update_type"] or "unknown")
    out = []
    for item in items:
        a = item["article_doi"]
        s = seeds[a]
        warnings = []
        if s["med_matches"] != 1:
            warnings.append("MED=" + str(s["med_matches"]))
        if not s["cr_usable"]:
            warnings.append("Crossref unavailable")
        if s["unresolved_target_pmids"]:
            warnings.append("Unresolved PMID " + ", ".join(s["unresolved_target_pmids"]))
        if orphan_links(snapshot, s):
            warnings.append("MED relation without PMID")
        for n in sorted(notices[a]) or [""]:
            pair = (a, n)
            notes = evidence.get(pair, {})
            check = matched.get(pair, {})
            pub = notes.get("notice_date", "")
            med = check.get("date", "")
            status, lag = _dates(item["published"], pub, med)
            state = (
                "both"
                if pair in routes and notes
                else "index"
                if pair in routes
                else ("local" if notes else "none")
            )
            out.append(
                dict(
                    **item,
                    notice_doi=n,
                    route="+".join(routes.get(pair, [])),
                    evidence=state,
                    event_date=notes.get("event_date", ""),
                    publisher_date=pub,
                    med_date=med,
                    date_state=status,
                    notice_minus_item_days=lag,
                    change_note=notes.get("change_note", ""),
                    change_note_zh=notes.get("change_note_zh", ""),
                    source_url=notes.get("source_url", ""),
                    crossref_pair=check.get("pair_class", ""),
                    lookup_notes=" / ".join(warnings),
                    review_flags=flags.get(pair, ""),
                    other_types=";".join(sorted(excluded[a])),
                )
            )
    return out


def summary(rows):
    return dict(
        items=len({r["item_id"] for r in rows}),
        articles=len({r["article_doi"] for r in rows}),
        notices=len({r["notice_doi"] for r in rows} - {""}),
        queue_rows=len(rows),
        evidence=dict(Counter(r["evidence"] for r in rows)),
        dates=dict(Counter(r["date_state"] for r in rows)),
        identity=sha256(json.dumps(rows, sort_keys=True, ensure_ascii=False).encode()).hexdigest(),
    )
