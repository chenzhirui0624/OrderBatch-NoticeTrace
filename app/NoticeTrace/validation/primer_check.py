"""Masked narrative-paragraph retrieval using the explicit bibr links in PLOS Primers."""

import argparse
import json
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

import sql_check
from mentions_input import require
from passage_check import EX, METHODS, assign, digest, key, read, summarize, write_csv
from passage_reference import reference

from noticetrace.locate import rank
from noticetrace.locate_input import restore

TARGET = Path(__file__).with_name("primer_totals.json")
DATA = EX / "primers"
FIRST = "e9bca2f82c00cbfe63f802e932fdb22ec330dcbf43b80b9b6b708fce891f9d5a"


def validate_lookup(lookup):
    """Rebuild notice routes from the retained fields, including failed or mismatched lookups."""
    ledger = read(DATA / "exceptions.json")
    seeds = {s["article_doi"]: s for s in lookup["seeds"]}
    cases = {r["requested"]: r for r in ledger}
    require(
        len(ledger) == len(cases)
        and set(cases) == {a for a, s in seeds.items() if not s["cr_usable"]},
        "Crossref exception ledger differs",
    )
    rejected = {}
    for a, r in cases.items():
        receipt = lookup["crossref"][a]
        require(
            r["med_matches"] == seeds[a]["med_matches"]
            and receipt["status"] == r["status"]
            and receipt.get("sha256") == r["digest"],
            "Lookup receipt differs",
        )
        if r["status"] == 200:
            rejected[a] = r
        else:
            require(
                r["status"] == 404 and r["returned"] is None and not receipt.get("DOI"),
                "Unhandled lookup status",
            )
    totals = {}
    sql_check.audit(DATA / "lookup.json", totals, {}, {}, mismatches=rejected)
    return dict(
        **next(iter(totals.values())),
        mismatched=len(rejected),
        unavailable=len(cases) - len(rejected),
        med_unique=sum(s["med_matches"] == 1 for s in seeds.values()),
    )


def check():
    for line in (EX.parent / "docs/primer-lock.txt").read_text(encoding="utf-8").splitlines()[1:]:
        locked, rel = line.split()
        require(
            sha256((EX.parent / rel).read_bytes()).hexdigest() == locked,
            "Plan or scorer has changed",
        )
    source = restore(read(DATA / "counts.json"))
    blind = rank(source)
    require(digest(blind) == FIRST, "The initial pre-assignment scores changed")
    lookup = read(DATA / "lookup.json")
    expected = set((DATA / "origins.txt").read_text(encoding="utf-8").splitlines())
    require(
        expected
        == {q["article_doi"] for q in source["queries"]}
        == {q["article_doi"] for q in lookup["seeds"]},
        "Different reference DOI inputs",
    )
    scored = rank(source, lookup)
    ranked, details, links, stats = scored
    require(
        [dict(r, notices="") for r in ranked] == blind[0] and details == blind[1],
        "Notice metadata changed rankings",
    )
    verified = reference(source, ranked, details)
    rev = dict(
        source,
        queries=[dict(q, candidates=q["candidates"][::-1]) for q in reversed(source["queries"])],
    )
    require(scored == rank(rev, lookup), "Order affects masked paragraph retrieval")

    # Only now read the separate positions and compare with both methods.
    docs = {d["story_id"]: d for d in read(DATA / "documents.json")}
    receipts = {p["story_id"]: p for p in read(DATA / "roster.json")["pages"]}
    labels = read(DATA / "targets.json")
    require(
        len(receipts) == len(docs) == len(labels)
        and set(receipts) == set(docs) == {t["story_id"] for t in labels},
        "Lost a source article",
    )
    truth = {}
    counts = Counter()
    for row in labels:
        s = row["story_id"]
        rec = receipts[s]
        d = docs[s]
        require(
            rec["receipt"]["status"] == 200 and d["sha256"] == rec["receipt"]["sha256"],
            "Unverified source",
        )
        require(
            rec["document_doi"] == row["document_doi"]
            and row["credit"]
            and row["license"].endswith("/by/4.0/"),
            "Article credit",
        )
        require(
            d["references"] == row["references"]
            and row["missing_ids"] == d["no_doi"]
            and d["paragraphs"] == row["paragraphs"]
            and d["queries"] == len(row["assigned"]),
            "Inconsistent XML projections",
        )
        counts.update(row["citation_links"])
        for a, pids in row["assigned"].items():
            require(len(set(pids)) == len(pids), "Duplicate citation")
            truth[s, a] = set(pids)
    require(
        len(truth) == len(ranked) and set(truth) == set(map(key, ranked)), "Unmatched reference"
    )
    require(
        counts["explicit_ids"]
        == sum(counts[k] for k in ("mapped", "no_doi", "missing_rid", "empty_text")),
        "Unaccounted xref IDs",
    )
    earlier = {
        q["article_doi"]
        for f in ("passages/counts.json", "sections/masked.json")
        for q in read(EX / f)["queries"]
    }
    pools = defaultdict(list)
    for d in details:
        pools[key(d)].append(d)
    rows = []
    for idx, r in enumerate(ranked, 1):
        k = key(r)
        pool = pools[k]
        positive = truth[k]
        n = docs[k[0]]["retained"]
        ids = {d["passage_id"] for d in pool}
        require(n == len(ids) == len(pool) and positive <= ids, "Unmapped paragraph")
        require(
            n == int(r["passages"]) and ids == {f"P{i:04}" for i in range(1, n + 1)},
            "Unexpected drop or renumbering",
        )
        eligible = 0 < len(positive) < n
        row = dict(
            story_id=k[0],
            article_doi=k[1],
            item_id=f"X{idx:03}",
            notices=int(r["notices"]),
            choices=n,
            assigned=len(positive),
            assigned_ids="|".join(sorted(positive)),
            eligible=int(eligible),
            title_terms=int(r["title_terms"]),
            first_paragraph=int(min(ids) in positive),
            reused=int(k[1] in earlier),
            full_terms=int(
                int(r["title_terms"]) > 0
                and any(
                    d["passage_id"] in positive and d["overlap"] == r["title_terms"] for d in pool
                )
            ),
        )
        assign(row, r, positive, pool)
        rows.append(row)
    primary = [r for r in rows if r["eligible"]]
    by_page = defaultdict(list)
    for r in primary:
        by_page[r["story_id"]].append(r)
    strata = []
    for heading, group in [
        ("all eligible", primary),
        ("one marked paragraph", [r for r in primary if r["assigned"] == 1]),
        ("multiple marked paragraphs", [r for r in primary if r["assigned"] > 1]),
        ("incomplete title overlap", [r for r in primary if not r["full_terms"]]),
        ("new DOI", [r for r in primary if not r["reused"]]),
        ("notice returned", [r for r in primary if r["notices"]]),
        ("no notice returned", [r for r in primary if not r["notices"]]),
    ]:
        record = summarize(group, heading)
        record["first_paragraph"] = sum(r["first_paragraph"] for r in group)
        strata.append(record)
    macro = {}
    for m in ("uniform", "first_paragraph", *METHODS):
        averages = []
        for group in by_page.values():
            hits = [
                Fraction(r["assigned"], r["choices"])
                if m == "uniform"
                else r[m]
                if m == "first_paragraph"
                else int(r[m] == "assigned")
                for r in group
            ]
            averages.append(Fraction(sum(hits), len(group)))
        macro[m] = round(100 * float(sum(averages) / len(averages)), 3)
    out = dict(
        sql=validate_lookup(lookup),
        pre_assignment_sha256=digest(blind),
        with_lookup_sha256=digest(scored),
        inputs={p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(DATA.glob("*.json"))},
        articles=len(docs),
        unique_dois=len(expected),
        links=dict(counts),
        verified=verified,
        score_frame=stats,
        paragraphs=sum(d["retained"] for d in docs.values()),
        dropped=sum(d["paragraphs"] - d["retained"] for d in docs.values()),
        references=sum(d["references"] for d in docs.values()),
        no_doi=sum(d["no_doi"] for d in docs.values()),
        missing_titles=sum(d["missing_titles"] for d in docs.values()),
        positions=sum(map(len, truth.values())),
        unmapped=sum(not v for v in truth.values()),
        no_alternative=sum(len(v) == docs[k[0]]["retained"] for k, v in truth.items()),
        prior_inputs=len(earlier & expected),
        notice_queries=sum(r["notices"] > 0 for r in rows),
        distinct_notices=len({x["notice_doi"] for x in links}),
        states={m: dict(Counter(r[m + "_state"] for r in primary)) for m in METHODS},
        by_page=macro,
        transitions=dict(Counter(x["overlap"] + " to " + x["bm25"] for x in primary)),
        strata=strata,
    )
    return out, rows, strata


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    results, queries, groups = check()
    require(results == read(TARGET), "Primer results changed")
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        write_csv(args.out / "primer_queries.csv", queries)
        write_csv(args.out / "primer_strata.csv", groups)
    print(json.dumps(results, indent=2, sort_keys=True))
