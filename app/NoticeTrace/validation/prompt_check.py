"""Audit retrieval against public editorial records. No web requests.

An optional source TSV repeats the decision comparison from the original file.
A trusted local comparator checkout verifies the stored classification outputs.
No person or anonymised manuscript ID enters the projection.
"""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

import sql_check
from compare_citecheck import COMMIT, load_classifier, readout
from order_check import reverse
from prompt_input import OUT, project, require

from noticetrace.audit import TYPES, audit
from noticetrace.collect import doi, read_pairs
from noticetrace.desk import queue
from noticetrace.evaluate import checked_routes, evaluate, orphan_links
from noticetrace.follow import read_seeds

HERE = Path(__file__).resolve().parent
COMP = HERE / "prompt_comparator.json"
TOTALS = HERE / "prompt_totals.json"
CHANGES = HERE / "prompt_decisions.json"


def data(path):
    return json.loads(path.read_text(encoding="utf-8"))


def table(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(path, rows):
    with path.open("x", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def limited(records, limit):
    result = set()
    for a, r in records.items():
        targets = dict.fromkeys(
            doi(x.get("DOI"))
            for x in r["updated-by"]
            if str(x.get("type", "")).strip().lower() in TYPES and doi(x.get("DOI")) not in ("", a)
        )
        result.update((a, n) for n in list(targets)[:limit])
    return result


def benchmark(snapshot, seeds, links, checkout):
    ordered = {
        a: {k: snapshot["crossref"][a][k] for k in ("DOI", "updated-by")}
        for a, z in seeds.items()
        if z["cr_usable"]
    }
    saved = data(COMP)
    require(
        len(seeds) == len(ordered) == saved["count"] and saved["commit"] == COMMIT,
        "Incomparable Crossref input",
    )
    if checkout:
        fn = load_classifier(checkout)
        require(readout(fn, ordered) == saved["original"], "Classifier readout changed")
        require(readout(fn, reverse(ordered)) == saved["reverse"], "Reverse readout changed")
    one = set(saved["original"].items())
    backwards = set(saved["reverse"].items())
    cr = {k for k, via in links.items() if "Crossref" in via}
    med = {k for k, via in links.items() if "MED" in via}
    require(limited(ordered, 1) == one, "First distinct target differs in this sample")
    require(limited(reverse(ordered), 1) == backwards, "Reversed order differs")
    require(cr == limited(reverse(ordered), 9999), "Order changed all-target assignment")
    require(cr | med == set(links), "Missing route")
    return dict(
        single=one,
        reverse=backwards,
        two=limited(ordered, 2),
        crossref=cr,
        med=med,
        union=cr | med,
    )


def differences(missing, extra):
    gap = data(OUT / "different.json")
    discrepancy = missing | extra
    require(set(read_pairs(OUT / "different.csv")) == discrepancy, "Diagnostic input mismatch")
    fields, excluded = audit(gap)
    audited = {(r["article_doi"], r["notice_doi"]): r for r in fields}
    require(
        set(audited) == discrepancy and len(fields) == len(discrepancy) and not excluded,
        "Two-ended comparison omitted rows",
    )
    returned = {r["requested"]: r for r in table(OUT / "returned.csv")}
    for k, t in gap["crossref"].items():
        require(t["status"] == 200, "Unexpected Crossref response")
        if k in returned:
            r = returned[k]
            require(
                k != doi(r["returned"])
                and doi(r["returned"])
                and "DOI" not in t
                and r["response_sha256"] == t["sha256"]
                and r["time_utc"] == t["time"],
                "Response receipt mismatch",
            )
        else:
            require(k == doi(t["DOI"]), "Unexpected substitute identifier")
    require(set(returned) <= {n for a, n in missing}, "New returned identifier")
    general = Counter(t["pair_class"] for t in fields)
    warning = set()
    for pair, rec in audited.items():
        relations = gap["med"].get(rec["notice_pmid"], {}).get("relations", [])
        if any(
            z["source"] == "MED"
            and z["id"] == rec["article_pmid"]
            and z["type"] == "Expression of concern for"
            for z in relations
        ):
            warning.add(pair)
    info = dict(
        pairs=len(fields),
        identifiers=len(gap["crossref"]),
        classes=dict(general),
        mismatched_doi=len(returned),
        missing_with_status=len(warning & missing),
        status_and_different_id=sum(n in returned for a, n in warning & missing),
        missing_without_notice_pmid=sum(not audited[p]["notice_pmid"] for p in missing),
        extra_reciprocal_crossref=sum(
            audited[k]["cr_article"] == audited[k]["cr_notice"] == "match" for k in extra
        ),
        extra_reciprocal_med=sum(
            audited[k]["epmc_article"] == audited[k]["epmc_notice"] == "match" for k in extra
        ),
    )
    return info, audited, warning, returned


def compute(source=None, checkout=None):
    frozen = OUT / "lookup.json"
    snap = data(frozen)
    seeds, links = checked_routes(snap)
    require(sorted(seeds) == read_seeds(OUT / "origins.txt"), "Article seed mismatch")
    use = table(OUT / "frequencies.csv")
    freq = {(r["article_doi"], r["notice_doi"]): int(r["source_rows"]) for r in use}
    ref = set(freq)
    require(
        len(use) == len(ref)
        and sorted(ref) == read_pairs(OUT / "reference.csv")
        and min(freq.values()) > 0
        and {a for a, n in ref} == set(seeds),
        "Pair or frequency mismatch",
    )
    routes, unlisted, score = evaluate(snap, sorted(ref))
    raw = {}
    sql_check.audit(frozen, raw, {}, {})
    methods = benchmark(snap, seeds, links, checkout)
    union = methods["union"]
    missing, extra = ref - union, union - ref
    require(
        score["found"] == len(ref & union)
        and len(unlisted) == len(extra)
        and len(routes) == len(ref),
        "Scoring mismatch",
    )
    diag, retested, warning, returned = differences(missing, extra)
    oldfiles = sorted(OUT.parent.glob("**/*follow.json"))
    require(len(oldfiles) == 16, "Changed set of pre-existing article searches")
    past = {r["article_doi"] for p in oldfiles for r in data(p)["seeds"]}
    unqueried = {p for p in ref if p[0] not in past}
    # One identifier per article probes the software's flags. These are test inputs,
    # not editorial actions. There are no names, actual texts or time stamps.
    q = queue(
        snap,
        [dict(item_id=str(i), article_doi=a, published="") for i, a in enumerate(sorted(seeds))],
    )
    flagged = {r["article_doi"] for r in q if "MED relation without PMID" in r["lookup_notes"]}
    empty = {r["article_doi"] for r in q if not r["notice_doi"]}
    orphans = {a: orphan_links(snap, r) for a, r in seeds.items()}
    require(
        {a for a, n in orphans.items() if n} == flagged
        and empty == set(seeds) - {a for a, n in union},
        "Desk follow-up mismatch",
    )
    loaded = None
    if source:
        counted, changed = project(source)
        require(counted == freq, "Tabular projection differs from source")
        loaded = {k: sum(p in targets for p in changed) for k, targets in methods.items()}
    scores = []
    for k, m in methods.items():
        hits = m & ref
        scores.append(
            dict(
                method=k,
                alert_articles=len({a for a, n in m}),
                candidates=len(m),
                matched_pairs=len(hits),
                unlisted=len(m - ref),
                missing=len(ref - m),
                represented_rows=sum(freq[p] for p in hits),
                previously_unqueried_pairs=len(unqueried & m),
                gained_vs_single=len(hits - methods["single"]),
                lost_vs_single=len((methods["single"] & ref) - m),
            )
        )
    rows = []
    for a, n in sorted(ref | union):
        key = a, n
        rec = retested.get(key, {})
        rows.append(
            dict(
                article_doi=a,
                notice_doi=n,
                source_rows=freq.get(key, 0),
                comparison="matched"
                if key in ref & union
                else "missing"
                if key in ref
                else "unlisted",
                route="+".join(links.get(key, [])) or "neither",
                **{k: int(key in v) for k, v in methods.items()},
                article_had_candidate=int(a not in empty),
                med_mentions_without_pmid=orphans[a],
                appeared_earlier=int(a in past),
                diag_article_pmid=rec.get("article_pmid", ""),
                diag_notice_pmid=rec.get("notice_pmid", ""),
                diag_crossref_from_article=rec.get("cr_article", ""),
                diag_crossref_from_notice=rec.get("cr_notice", ""),
                diag_med_from_article=rec.get("epmc_article", ""),
                diag_med_from_notice=rec.get("epmc_notice", ""),
                diag_returned_doi=returned.get(n, {}).get("returned", ""),
                diag_concern=int(key in warning),
            )
        )
    totals = dict(
        eligible=sum(freq.values()),
        source_pairs=len(ref),
        articles=len(seeds),
        articles_by_specified_notices={
            str(k): n for k, n in Counter(Counter(a for a, b in ref).values()).items()
        },
        distinct_notices=len({n for a, n in ref}),
        previous_articles=len(set(seeds) & past),
        previous_pairs=len(ref - unqueried),
        med_doi_unique=sum(s["med_matches"] == 1 for s in seeds.values()),
        method=scores,
        paths=score["routes"],
        database_comparison=next(iter(raw.values())),
        diagnostic=diag,
        single_reversed_different=len(methods["single"] - methods["reverse"]),
        med_mentions_without_pmid=sum(orphans.values()),
        flagged_articles=len(flagged),
        no_candidate=len(empty),
        no_candidate_but_flagged=len(empty & flagged),
        missing_pairs_with_warning=sum(a in flagged for a, n in missing),
        missing_pairs_despite_candidate=sum(a not in empty for a, n in missing),
        fully_recovered_articles=len(set(seeds) - {a for a, n in missing}),
        neither_flag_nor_candidate=len(empty - flagged),
    )
    return totals, scores, rows, loaded


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, help="CSV destination. Files will not be overwritten")
    ap.add_argument("--source", type=Path, help="Unmodified 7wn43 TSV from OSF")
    ap.add_argument("--checkout", type=Path, help="Trusted checkout of citecheck 0.2.0")
    args = ap.parse_args()
    result, scores, rows, loaded = compute(args.source, args.checkout)
    require(result == data(TOTALS), "Unexpected retrieval or overlap result")
    if loaded is not None:
        require(loaded == data(CHANGES), "Decision comparison differs from the saved aggregates")
        print(
            "External identifiers, frequencies and per-method change counts verified from the original public file."
        )
    else:
        print(
            "Offline DOI projection only. Supply --source to recheck the two changes in the OSF file."
        )
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        write(args.out / "prompt_pairs.csv", rows)
        write(args.out / "prompt_methods.csv", scores)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
