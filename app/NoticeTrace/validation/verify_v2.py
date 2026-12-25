"""Offline reconstruction of the calendar, review, follow and unpaired-notice examples."""

import csv
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

from pubmed_check import evaluate

from noticetrace.audit import audit, summarize
from noticetrace.collect import read_pairs
from noticetrace.compare import compare, other_updates
from noticetrace.follow import article_candidates, assemble, read_seeds
from noticetrace.reconcile import candidates
from noticetrace.review import join
from noticetrace.review import summarize as web_counts

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
VAL = ROOT / "validation"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def require(ok, label):
    if not ok:
        raise ValueError(label)


def verify():
    data = load(EXAMPLES / "calendar2024.json")
    pilot = load(EXAMPLES / "may2024.json")
    xml = load(VAL / "pubmed_calendar.json")
    require(evaluate(data, xml) == xml, "XML projection comparison failed")
    rows, exclusions = audit(data)
    pilot_rows, _ = audit(pilot)
    require(
        sorted([r for r in rows if r["date"][5:7] == "05"], key=str) == sorted(pilot_rows, key=str),
        "Pilot pair disagreement",
    )
    cr = data["crossref"]
    require(
        all(k == v["DOI"].lower() and v["status"] == 200 for k, v in cr.items()),
        "Invalid fixed Crossref record",
    )
    require(
        all(
            rec[f] == cr[k][f]
            for k, rec in pilot["crossref"].items()
            for f in ("updated-by", "update-to")
        ),
        "Batch and singleton disagreement",
    )
    # Independent tuple join for the fixed, normalized public records.
    for src, target, field in (
        ("article", "notice", "updated-by"),
        ("notice", "article", "update-to"),
    ):
        edges = {
            (d, v["DOI"].lower())
            for d, rec in cr.items()
            for v in rec[field]
            if v["type"] in ("erratum", "correction", "corrigendum")
        }
        expected = [(r[src + "_doi"], r[target + "_doi"]) in edges for r in rows]
        require(expected == [r["cr_" + src] == "match" for r in rows], "DOI edge comparison failed")
    result = {
        "calendar": summarize(rows, exclusions),
        "rules": compare(data, rows)[1],
        "months": [],
        "xml": xml["summary"],
        "matched_pilot_records": len(pilot["crossref"]),
        "crossref_urls": len({r["url"] for r in cr.values()}),
        "crossref_dois": len(cr),
        "unique_paired_notices": len({r["notice_pmid"] for r in rows}),
    }
    for i, window in enumerate(data["meta"]["windows"], 1):
        month = f"2024-{i:02d}"
        sub = [r for r in rows if r["date"].startswith(month)]
        n = sum(r["date"].startswith(month) for r in data["notices"].values())
        require(n == window["notices"], "Window count mismatch")
        result["months"].append(
            {
                "month": month,
                "notices": n,
                "pairs": len(sub),
                "both": sum(r["pair_class"] == "both" for r in sub),
                "unpaired": n - len({r["notice_pmid"] for r in sub}),
            }
        )
    with (EXAMPLES / "publisher_review.csv").open(encoding="utf-8-sig", newline="") as f:
        reviews = join(data, csv.DictReader(f))
    result["web"] = web_counts(reviews)
    ledger = load(EXAMPLES / "publisher_anchors.json")
    require(
        {(r["id"], r["side"]) for r in ledger if r["route"] == "pages"}
        == {(r["id"], s) for r in reviews for s in ("a", "n")},
        "Missing endpoint attempt",
    )
    require(
        {(r["id"], r["side"]) for r in ledger if r.get("hits")}
        == {(r["id"], s) for r in reviews for s in ("a", "n") if r[s + "_code"] == "direct"},
        "Captured anchor disagreement",
    )
    follow = load(EXAMPLES / "follow.json")
    seeds = read_seeds(EXAMPLES / "seeds.txt")
    sample = article_candidates(seeds, follow["med"], follow["crossref"])
    replay = assemble(
        sample, follow["med"], follow["crossref"], follow["requests"], follow["meta"]["query"]
    )
    require(replay == follow, "Discovery replay failed")
    pairs = {(r["article_doi"], r["notice_doi"]): r["via"] for r in follow["discovery"]}
    references = set(read_pairs(EXAMPLES / "external.csv"))
    overlaps = references & {(r["article_doi"], r["notice_doi"]) for r in rows}
    found = references & set(pairs)
    calendar_pairs = {(r["article_doi"], r["notice_doi"]) for r in rows}
    result["discovery"] = {
        "discovered_calendar_overlap": len(set(pairs) & calendar_pairs),
        "seed_dois": len(seeds),
        "pairs": len(pairs),
        "sources": dict(Counter("+".join(v) for v in pairs.values())),
        "extra_updates": len(list(other_updates(follow))),
        "reference_recovered": len(found),
        "reference_total": len(references),
        "calendar_overlap": len(overlaps),
        "reference_recovered_sources": dict(Counter("+".join(pairs[k]) for k in found)),
        "without_candidate": len(set(seeds) - {a for a, n in pairs}),
    }
    hints = list(candidates(data, xml))
    hint_pairs = {
        (r["candidate_article_doi"], r["notice_doi"]) for r in hints if r["candidate_article_doi"]
    }
    require(set(read_pairs(EXAMPLES / "candidates.csv")) == hint_pairs, "Hint export differs")
    cand = load(EXAMPLES / "candidates.json")
    require(set(map(tuple, cand["pairs"])) == hint_pairs, "Candidate recheck input differs")
    result["unlinked"] = dict(Counter(r["evidence"] for r in hints))
    result["candidate_recheck"] = summarize(*audit(cand))
    result["input_sha256"] = {
        f.name: sha256(f.read_bytes()).hexdigest()
        for f in [
            *(
                EXAMPLES / s
                for s in (
                    "calendar2024.json",
                    "candidates.json",
                    "external.json",
                    "follow.json",
                    "may2024.json",
                    "publisher_anchors.json",
                    "candidates.csv",
                    "external.csv",
                    "publisher_review.csv",
                )
            ),
            EXAMPLES / "seeds.txt",
            VAL / "pubmed_calendar.json",
        ]
    }
    return result


if __name__ == "__main__":
    results = verify()
    print(json.dumps(results, indent=2, sort_keys=True))
    require(results == load(VAL / "expected_v2.json"), "Archived results differ")
