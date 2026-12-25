"""Evaluate article-only retrieval against an independently supplied list of positive pairs."""

from collections import Counter

from .audit import audit
from .compare import rule_flags
from .follow import article_candidates, assemble

COLUMNS = (
    "article_doi",
    "notice_doi",
    "route",
    "found",
    "via_med",
    "via_crossref",
    "cr_literal",
    "cr_first",
    "cr_any_target",
    "med_records",
    "crossref_usable",
    "med_unresolved_pmids",
)


def checked_routes(snapshot):
    """Validate the discovery ledger against the frozen source records, including zero-hit seeds."""
    meta = snapshot["meta"]
    if meta.get("origin") != "article_doi" or meta.get("mode") != "pairs":
        raise ValueError("This operation requires a follow snapshot")
    audit(snapshot)
    keys = [s["article_doi"] for s in snapshot["seeds"]]
    if keys != sorted(set(keys)) or meta.get("seed_count") != len(keys):
        raise ValueError("Inconsistent article input list")
    items = article_candidates(keys, snapshot["med"], snapshot["crossref"])
    checked = assemble(
        items, snapshot["med"], snapshot["crossref"], snapshot.get("requests", []), ""
    )
    for field in ("seeds", "pairs", "discovery"):
        if checked[field] != snapshot[field]:
            raise ValueError("Discovery disagrees with the saved records in " + field)
    if meta.get("n_notices") != checked["meta"]["n_notices"]:
        raise ValueError("Notice count differs from discovered pairs")
    return {s["article_doi"]: s for s in items}, {
        (r["article_doi"], r["notice_doi"]): r["via"] for r in checked["discovery"]
    }


WORKLOAD = (
    "article_doi",
    "med_records",
    "cr_usable",
    "med_links_without_pmid",
    "unresolved_pmids",
    "candidates",
    "reference_pairs",
    "recovered",
    "additional",
    "missed",
)


def orphan_links(snapshot, seed):
    """An Erratum in relation without a numeric PMID is an observation, never an exact edge."""
    record = snapshot["med"].get(seed["article_pmid"], {})
    return sum(
        e["type"] == "Erratum in" and e["source"] == "MED" and not str(e["id"]).isdigit()
        for e in record.get("relations", [])
    )


def workload(snapshot, rows, extra):
    """One row per queried article, including cases absent from a positive reference list."""
    references = Counter(r["article_doi"] for r in rows)
    found = Counter(r["article_doi"] for r in rows if r["found"] == "1")
    residual = Counter(r["article_doi"] for r in extra)
    return [
        dict(
            article_doi=a,
            med_records=str(s["med_matches"]),
            cr_usable=str(int(s["cr_usable"])),
            med_links_without_pmid=str(orphan_links(snapshot, s)),
            unresolved_pmids=";".join(s["unresolved_target_pmids"]),
            candidates=str(found[a] + residual[a]),
            reference_pairs=str(references[a]),
            recovered=str(found[a]),
            additional=str(residual[a]),
            missed=str(references[a] - found[a]),
        )
        for s in snapshot["seeds"]
        for a in [s["article_doi"]]
    ]


def evaluate(snapshot, references):
    seeds, candidates = checked_routes(snapshot)
    reference = set(references)
    if not reference or any(a not in seeds for a, n in reference):
        raise ValueError("Every reference must correspond to an input article DOI")
    result = []
    for a, n in sorted(reference):
        seed = seeds[a]
        routes = candidates.get((a, n), [])
        via_med, via_cr = "MED" in routes, "Crossref" in routes
        flags = {}
        if seed["cr_usable"]:
            flags = rule_flags(snapshot["crossref"][a]["updated-by"], n)
            if (flags["standard"] == "1") != via_cr:
                raise ValueError("Discovery and exact matching disagree")
        result.append(
            dict(
                article_doi=a,
                notice_doi=n,
                route="+".join(routes) or "neither",
                found=str(int(bool(routes))),
                via_med=str(int(via_med)),
                via_crossref=str(int(via_cr)),
                cr_literal=flags.get("literal", ""),
                cr_first=flags.get("first", ""),
                cr_any_target=flags.get("any_target", ""),
                med_records=str(seed["med_matches"]),
                crossref_usable=str(int(seed["cr_usable"])),
                med_unresolved_pmids=";".join(seed["unresolved_target_pmids"]),
            )
        )
    additional = [
        dict(article_doi=a, notice_doi=n, via=";".join(candidates[a, n]))
        for a, n in sorted(set(candidates) - reference)
    ]
    stats = {
        k: sum(r[k] == "1" for r in result)
        for k in (
            "found",
            "via_med",
            "via_crossref",
            "cr_literal",
            "cr_first",
            "cr_any_target",
            "crossref_usable",
        )
    }
    counts = workload(snapshot, result, additional)
    stats.update(
        reference_pairs=len(reference),
        reference_articles=len({a for a, n in reference}),
        queries=len(seeds),
        candidates=len(candidates),
        additional_pairs=len(additional),
        med_unique=sum(r["med_records"] == "1" for r in counts),
        cr_usable_inputs=sum(r["cr_usable"] == "1" for r in counts),
        inputs_without_candidates=sum(r["candidates"] == "0" for r in counts),
        inputs_with_candidates=sum(r["candidates"] != "0" for r in counts),
        med_links_without_pmid=sum(int(r["med_links_without_pmid"]) for r in counts),
        inputs_with_unresolved_pmids=sum(bool(r["unresolved_pmids"]) for r in counts),
        routes=dict(Counter(r["route"] for r in result)),
        interpretation="Positive reference pairs only. Other candidates require separate review. An empty result does not establish absence.",
    )
    return result, additional, stats
