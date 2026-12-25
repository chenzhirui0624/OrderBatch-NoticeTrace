"""Trace leads and abstentions through a full journal catalogue, publisher evidence and follow."""

import csv
import json
import re
import unicodedata
from collections import Counter, defaultdict
from html import unescape
from pathlib import Path

from title_catalogue import entries, journals

from noticetrace.leads import annotate, screen

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "examples/titles"


def check(condition, message):
    if not condition:
        raise ValueError(message)


def csv_records(name):
    with (HERE / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def read(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def independent(records):
    """Separate token implementation. No reliance on the proposed title pairs."""
    by_title = defaultdict(list)
    notices = {}
    for r in records:
        text = unescape(re.sub(r"</?[A-Za-z][^<>]*>", "", r["title"] + " " + r["subtitle"]))
        text = unicodedata.normalize("NFKC", text).casefold()
        tokens = tuple("".join(c if c.isalnum() else " " for c in text).split())
        if not tokens:
            continue
        if tokens[0] in {"correction", "erratum", "corrigendum"}:
            stem = tokens[2:] if tokens[1:2] in {("to",), ("of",), ("for",)} else tokens[1:]
            notices[r["doi"]] = (r["journal"], stem, r["year"])
        else:
            by_title[r["journal"], tokens].append((r["doi"], r["year"]))
    pairs = set()
    for n, (j, title, y) in notices.items():
        eligible = [a for a, year in by_title[j, title] if int(year) <= int(y)]
        if len(eligible) == 1 and len(title) >= 5:
            pairs.add((eligible[0], n))
    return pairs, set(notices)


def analyze():
    catalog = read("records.json")
    metadata = journals()
    check([{k: j[k] for k in metadata[0]} for j in catalog] == metadata, "Changed journal list")
    actual = list(entries(catalog))
    check(actual == csv_records("catalogue.csv"), "Changed catalogue")
    lookup = {r["DOI"].lower(): r for j in catalog for r in j["records"]}
    check(len(lookup) == len(actual), "Duplicate identifier")
    for j in catalog:
        count = len(j["records"])
        check(sum(r["n"] for r in j["requests"]) == count, "Journal query count mismatch")
        check(
            all(
                r["total"] == count and r["status"] == 200 and len(r["sha256"]) == 64
                for r in j["requests"]
            ),
            "Unexpected query response",
        )
        check(
            all(set(r["ISSN"]) & {j["issn"], j["print_issn"]} for r in j["records"]),
            "Different journal",
        )
        check(
            all(
                2010 <= r["published"]["date-parts"][0][0] <= 2026
                and len(r.get("title", [])) <= 1
                and len(r.get("subtitle", [])) <= 1
                for r in j["records"]
            ),
            "Ambiguous year or title",
        )
    proposals, labels = independent(actual)
    rows, summary = screen(HERE / "catalogue.csv")
    check(labels == {r["notice_doi"] for r in rows}, "Changed prefix set")
    check(
        proposals
        == {(r["possible_article_doi"], r["notice_doi"]) for r in rows if r["status"] == "lead"},
        "Changed lead assignment",
    )
    snap = read("follow.json")
    keys = {a for a, n in proposals}
    check(
        sorted(keys)
        == (HERE / "origins.txt").read_text().splitlines()
        == [s["article_doi"] for s in snap["seeds"]],
        "Queried originals changed",
    )
    check(
        not snap["med"] and all(s["cr_usable"] for s in snap["seeds"]),
        "Check index availability anew",
    )
    rows = annotate(rows, HERE / "inspection.csv", snap)
    assessments = csv_records("inspection.csv")
    check(len(assessments) == len(proposals), "Missing review")
    for i, r in enumerate(rows, 1):
        if r["status"] == "lead":
            check(r["case_id"] == f"T{i:03d}", "Unexpected lead identifier")
    eligible = {"correction", "erratum", "corrigendum"}
    typed = {
        (a, e["DOI"].lower())
        for a, r in lookup.items()
        for e in r.get("updated-by", [])
        if e["type"].lower() in eligible
    }
    reverse = {
        (e["DOI"].lower(), n)
        for n, r in lookup.items()
        for e in r.get("update-to", [])
        if e["type"].lower() in eligible
    }
    check(typed == reverse, "Crossref catalogue directions differ")
    retrieved = {(r["article_doi"], r["notice_doi"]) for r in snap["discovery"]}
    check(retrieved == {(a, n) for a, n in typed if a in keys}, "Query and catalogue links differ")
    known = {
        (r["article_doi"], r["notice_doi"]) for r in csv_records("../communication/evidence.csv")
    }
    original_hits = {
        (r["article_doi"], r["notice_doi"])
        for r in read("../communication/follow.json")["discovery"]
    }
    check({v for p in known for v in p} <= lookup.keys(), "Original cases outside catalogue")
    confirmed = {
        (r["article_doi"], r["notice_doi"]) for r in assessments if r["assessment"] == "supported"
    }

    def segment(names):
        members = {j["journal"] for j in names}
        all_dois = {r["doi"] for r in actual if r["journal"] in members}
        subset = [r for r in rows if r["journal"] in members]
        leads = {(a, n) for a, n in proposals if n in all_dois}
        cr = {(a, n) for a, n in typed if n in all_dois}
        return dict(
            records=len(all_dois),
            prefixed=len(subset),
            leads=len(leads),
            no_proposal=len(subset) - len(leads),
            typed=len(cr),
            both=len(cr & leads),
            typed_only=len(cr - leads),
            supported=len(confirmed & leads),
            supported_no_index=len((confirmed & leads) - retrieved),
            status=dict(Counter(r["status"] for r in subset)),
            evidence=dict(Counter(r["assessment"] for r in subset if r["assessment"])),
        )

    result = dict(
        screen=summary,
        unique_proposed_articles=len(keys),
        retrieved_candidates=len(retrieved),
        all=segment(catalog),
        journals={j["journal"]: segment([j]) for j in catalog},
        overlap=dict(
            in_catalogue=len(known),
            typed=len(known & original_hits),
            leads=len(known & proposals),
            leads_among_misses=len((known - original_hits) & proposals),
            missed_by_both=len(known - proposals - original_hits),
        ),
    )
    for group in ("exploration", "extension"):
        result[group] = segment([j for j in catalog if j["group"] == group])
        names = {j["journal"] for j in catalog if j["group"] == group}
        check(
            all((r["group"] == group) == (r["journal"] in names) for r in assessments),
            "Changed group",
        )
    return result


if __name__ == "__main__":
    result = analyze()
    expected = json.loads((ROOT / "validation/titles.json").read_text(encoding="utf-8"))
    check(result == expected, "Title counts changed")
    for k in ("all", "overlap", "extension"):
        print(k, result[k])
