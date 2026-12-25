"""Abstaining title comparison. Results stay outside typed DOI edges and retrieval scores."""

import csv
import html
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

from .collect import doi

COLUMNS = (
    "journal",
    "notice_doi",
    "notice_year",
    "notice_title",
    "status",
    "match_count",
    "possible_article_doi",
    "article_year",
    "article_title",
)
LABELS = {
    "lead": ("Review title lead", "待核题名线索"),
    "generic": ("Label alone", "只有更正标签"),
    "short": ("Fewer than five words", "题名不足五词"),
    "absent": ("No matching title here", "目录内无同名原文"),
    "later": ("Only later titles", "只有更晚的同名记录"),
    "collision": ("More than one match", "多条同名记录"),
}
PREFIX = re.compile(r"^(?:erratum|correction|corrigendum)\b(?: (?:of|for|to)\b)? *")


def normalize(text):
    text = html.unescape(re.sub(r"</?[a-zA-Z][^<>]*>", "", text))
    text = unicodedata.normalize("NFKC", text).casefold()
    return " ".join(re.findall(r"[^\W_]+", text))


def catalogue(path):
    seen = set()
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        names = reader.fieldnames or []
        if not {"journal", "doi", "year", "title"} <= set(names) or len(names) != len(set(names)):
            raise ValueError("Expected unique columns including journal,doi,year,title")
        for r in reader:
            key = doi(r["doi"])
            journal = (r["journal"] or "").strip()
            year = (r["year"] or "").strip()
            if (
                None in r
                or None in r.values()
                or not key
                or not journal
                or not re.fullmatch(r"[1-9][0-9]{3}", year)
            ):
                raise ValueError("Invalid catalogue row on line " + str(reader.line_num))
            if key in seen:
                raise ValueError("Duplicate catalogue DOI " + key)
            seen.add(key)
            text = " ".join(t.strip() for t in [r["title"], r.get("subtitle", "")] if t.strip())
            yield journal, key, year, text, normalize(text)
    if not seen:
        raise ValueError("Empty title catalogue")


def screen(path):
    originals = defaultdict(list)
    notices = []
    totals = Counter()
    for journal, key, year, text, normalized in catalogue(path):
        totals["records"] += 1
        if not normalized:
            totals["missing"] += 1
            continue
        prefix = PREFIX.match(normalized)
        if prefix:
            notices.append((journal, key, year, text, normalized[prefix.end() :]))
        else:
            originals[journal, normalized].append((key, year, text))
    rows = []
    for journal, key, year, text, stem in sorted(notices):
        hits = originals.get((journal, stem), [])
        eligible = [h for h in hits if h[1] <= year]
        if not stem:
            status = "generic"
        elif len(stem.split()) < 5:
            status = "short"
        elif not hits:
            status = "absent"
        elif not eligible:
            status = "later"
        elif len(eligible) != 1:
            status = "collision"
        else:
            status = "lead"
        target, when, title = eligible[0] if status == "lead" else ("", "", "")
        rows.append(
            dict(
                zip(
                    COLUMNS,
                    (journal, key, year, text, status, str(len(eligible)), target, when, title),
                )
            )
        )
    states = Counter(r["status"] for r in rows)
    return rows, dict(
        records=totals["records"],
        missing_titles=totals["missing"],
        distinct_original_titles=len(originals),
        repeated_original_titles=sum(len(v) > 1 for v in originals.values()),
        prefixed_records=len(rows),
        leads=states["lead"],
        abstentions=len(rows) - states["lead"],
        status=dict(states),
        meaning="Unverified title leads only. Check the publisher before using any pair.",
    )


ASSESSMENTS = {
    "supported": ("Publisher evidence supports the pair", "出版方证据支持"),
    "uncertain": ("Evidence inconclusive", "出处不足以确认"),
    "unavailable": ("Evidence unavailable", "无法取得可核证据"),
    "contradicted": ("Publisher evidence conflicts", "出版方证据不符"),
}
ANNOTATIONS = ("case_id", "assessment", "source_url", "checked_utc", "method", "discovery_check")


def annotate(rows, inspection=None, snapshot=None):
    """Attach observations only after screening. Never promote a lead to a typed link."""
    from .desk import _read
    from .evaluate import checked_routes
    from .review import safe_url

    by_pair = {(r["possible_article_doi"], r["notice_doi"]) for r in rows if r["status"] == "lead"}
    seen = {}
    ids = set()
    if inspection:
        for obs in _read(inspection, ("article_doi", "notice_doi", *ANNOTATIONS[:-1])):
            key = (doi(obs["article_doi"]), doi(obs["notice_doi"]))
            if key not in by_pair or key in seen or obs["case_id"] in ids:
                raise ValueError(
                    "Each inspection must identify one distinct proposed pair and case"
                )
            if obs["assessment"] not in ASSESSMENTS:
                raise ValueError("Unknown inspection result")
            safe_url(obs["source_url"])
            seen[key] = {k: obs[k] for k in ANNOTATIONS[:-1]}
            ids.add(obs["case_id"])
    seeds, matches = checked_routes(snapshot) if snapshot is not None else ({}, {})
    if snapshot is not None and not {a for a, n in by_pair} <= seeds.keys():
        raise ValueError("Discovery snapshot must cover every proposed original")
    result = []
    for row in rows:
        a, n = row["possible_article_doi"], row["notice_doi"]
        info = dict.fromkeys(ANNOTATIONS, "")
        if a:
            info.update(seen.get((a, n), {}))
            if snapshot is not None:
                info["discovery_check"] = "+".join(matches.get((a, n), [])) or "not_returned"
        result.append({**row, **info})
    return result
