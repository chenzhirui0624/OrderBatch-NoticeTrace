"""Recompute the section test and compare two structural projections without the original HTML."""

import argparse
import json
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

from mentions_input import require
from passage_check import EX, METHODS, assign, digest, key, read, summarize, write_csv
from passage_reference import reference

from noticetrace.locate import rank

TARGET = Path(__file__).with_name("section_totals.json")
DATA = EX / "sections"
PAGES = EX / "digest"


def analyze(variant, follow):
    source = read(DATA / (variant + ".json"))
    predicted = rank(source, follow)
    ranked, details, links, stats = predicted
    alternate = reference(source, ranked, details)
    opposite = dict(
        source,
        queries=[dict(q, candidates=q["candidates"][::-1]) for q in reversed(source["queries"])],
    )
    require(rank(opposite, follow) == predicted, "Reversal changed a ranking")
    titles = read(DATA / "titles.json")
    expected = set((PAGES / "origins.txt").read_text(encoding="utf-8").splitlines())
    require(set(titles["articles"]) == expected, "Crossref titles differ from input IDs")
    for q in source["queries"]:
        article = titles["articles"][q["article_doi"]]
        receipt = titles["requests"][article["request"]]
        require(
            q["title"] == article["title"] and receipt["status"] in (200, 404),
            "Unexpected sourced title",
        )
    # Independent targets enter only after ranking.
    blocks = read(DATA / "blocks.json")
    browser = read(DATA / "browser.json")
    require(blocks == browser["rows"], "HTML parser projections disagree")
    original = {r["page_id"]: r for r in read(PAGES / "observations.json")["pages"]}
    required = {}
    sizes = {}
    pilot = {"G001"}
    for page in blocks:
        story = page["story_id"]
        raw = original[story]
        if "/2025/05/09/" in raw["item_url"]:
            pilot.add(story)
        require(
            page["source_sha256"] == raw["sha256"] and len(page["positions"]) == len(raw["links"]),
            "Source digest or DOI count differs",
        )
        sizes[story] = len(page["blocks"])
        for n, a in zip(page["positions"], raw["links"]):
            require(0 <= n <= sizes[story], "Impossible section number")
            group = required.setdefault((story, a), set())
            if n:
                group.add(f"B{n:02}")
    require(
        set(original) == set(sizes)
        and {k for k in required if sizes[k[0]]} == set(map(key, ranked)),
        "Different digest frame",
    )
    observed = defaultdict(list)
    for d in details:
        observed[key(d)].append(d)
    outcomes = []
    for r in ranked:
        k = key(r)
        n = sizes[k[0]]
        pool = observed[k]
        require(
            set(d["passage_id"] for d in pool) == {f"B{i:02}" for i in range(1, n + 1)},
            "Invalid section set",
        )
        positive = required[k]
        eligible = 0 < len(positive) < n
        row = dict(
            variant=variant,
            story_id=k[0],
            article_doi=k[1],
            notices=int(r["notices"]),
            choices=n,
            assigned=len(positive),
            assigned_ids="|".join(sorted(positive)),
            eligible=int(eligible),
            title_terms=int(r["title_terms"]),
            pilot=int(k[0] in pilot),
            full_terms=int(
                int(r["title_terms"]) > 0
                and any(
                    d["passage_id"] in positive and d["overlap"] == r["title_terms"] for d in pool
                )
            ),
        )
        assign(row, r, positive, pool)
        outcomes.append(row)
    primary = [r for r in outcomes if r["eligible"]]
    styles = [
        ("all choices", primary),
        ("with notice", [r for r in primary if r["notices"]]),
        ("without notice", [r for r in primary if not r["notices"]]),
        ("omit two pilots", [r for r in primary if not r["pilot"]]),
        ("two sections", [r for r in primary if r["choices"] == 2]),
        ("three or more", [r for r in primary if r["choices"] >= 3]),
        ("incomplete title overlap", [r for r in primary if not r["full_terms"]]),
        ("one linked section", [r for r in primary if r["assigned"] == 1]),
    ]
    strata = [dict(variant=variant, **summarize(rows, name)) for name, rows in styles]
    by_page = defaultdict(list)
    for r in primary:
        by_page[r["story_id"]].append(r)
    macro = {}
    for m in ("uniform", *METHODS):
        values = []
        for group in by_page.values():
            hit = [
                Fraction(r["assigned"], r["choices"]) if m == "uniform" else int(r[m] == "assigned")
                for r in group
            ]
            values.append(Fraction(sum(hit), len(hit)))
        macro[m] = round(float(sum(values) / len(values)) * 100, 3)
    data = dict(
        score_sha256=digest(predicted),
        source_sha256=sha256((DATA / (variant + ".json")).read_bytes()).hexdigest(),
        pages=len(original),
        blocks=sum(sizes.values()),
        links=sum(len(r["positions"]) for r in blocks),
        paragraphs_kept=sum(x["kept"] for r in blocks for x in r["blocks"]),
        paragraphs_removed=sum(x["removed"] for r in blocks for x in r["blocks"]),
        verified=alternate,
        score_frame=stats,
        pilot=sorted(pilot),
        titles=sum(bool(r["title"]) for r in titles["articles"].values()),
        article_inputs=len(expected),
        unmapped=sum(not positive for positive in required.values()),
        all_assigned=sum(bool(v) and len(v) == sizes[k[0]] for k, v in required.items()),
        scope=dict(Counter(r["choices"] for r in primary)),
        by_page=macro,
        primary_states={m: dict(Counter(r[m + "_state"] for r in primary)) for m in METHODS},
        strata=strata,
    )
    data["scope"] = {str(k): v for k, v in data["scope"].items()}
    return data, outcomes, strata


def check():
    follow = read(PAGES / "follow.json")
    masked, results, groups = analyze("masked", follow)
    full, other, control = analyze("full", follow)
    require([key(r) for r in results] == [key(r) for r in other], "Two frames differ")
    transitions = dict(
        Counter(x["bm25"] + " to " + y["bm25"] for x, y in zip(other, results) if x["eligible"])
    )
    return (
        dict(masked=masked, full=full, full_to_masked=transitions),
        results + other,
        groups + control,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    results, rows, groups = check()
    require(results == read(TARGET), "Section totals changed")
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        write_csv(args.out / "section_queries.csv", rows)
        write_csv(args.out / "section_strata.csv", groups)
    print(json.dumps(results, indent=2, sort_keys=True))
