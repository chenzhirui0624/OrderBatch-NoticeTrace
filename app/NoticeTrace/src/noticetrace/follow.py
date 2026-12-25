"""Discover candidate updates from article DOIs without a pre-supplied notice."""

from collections import defaultdict
from pathlib import Path

from .audit import TYPES
from .batch import grouped
from .collect import doi, now, search


def read_seeds(path):
    entries = Path(path).read_text(encoding="utf-8-sig").splitlines()
    values = set()
    for i, raw in enumerate(entries, 1):
        if not raw.strip():
            continue
        key = doi(raw)
        if not key or any(c in key for c in ('"', "\\")):
            raise ValueError(f"Unsupported article DOI on line {i}")
        values.add(key)
    if not values:
        raise ValueError("Please provide one article DOI per line")
    return sorted(values)


def lookup(keys, cache, log):
    records = {}
    for start in range(0, len(keys), 16):
        batch = keys[start : start + 16]
        for key in batch:
            if not doi(key) or any(c in key for c in ('"', "\\")):
                raise ValueError("Unsupported DOI for MED query")
        query = "SRC:MED AND (" + " OR ".join('DOI:"' + key + '"' for key in batch) + ")"
        records.update({r["pmid"]: r for r in search(query, cache, log) if doi(r["doi"]) in batch})
    return records


def article_candidates(seeds, med, cr):
    """Return a reviewable record per seed, retaining DOI-less and ambiguous paths."""
    index = defaultdict(list)
    for r in med.values():
        index[doi(r["doi"])].append(r)
    result = []
    for key in seeds:
        matches = index[key]
        targets = set()
        if len(matches) == 1:
            targets = {
                str(e["id"])
                for e in matches[0]["relations"]
                if e["source"] == "MED" and e["type"] == "Erratum in" and str(e["id"]).isdigit()
            }
        rec = cr.get(key, {})
        ok = (
            doi(rec.get("DOI")) == key
            and rec.get("status") == 200
            and isinstance(rec.get("updated-by"), list)
        )
        ok = ok and all(isinstance(e, dict) for e in rec.get("updated-by", []))
        updates = rec.get("updated-by", []) if ok else []
        cr_targets = {
            doi(e.get("DOI")) for e in updates if str(e.get("type", "")).lower().strip() in TYPES
        } - {"", key}
        result.append(
            {
                "article_doi": key,
                "med_matches": len(matches),
                "article_pmid": matches[0]["pmid"] if len(matches) == 1 else "",
                "target_pmids": sorted(targets),
                "cr_usable": ok,
                "target_dois": sorted(cr_targets),
            }
        )
    return result


def assemble(candidates, med, cr, log, label):
    links = defaultdict(set)
    for s in candidates:
        a = s["article_doi"]
        unresolved = []
        for target in s["target_pmids"]:
            n = doi(med.get(target, {}).get("doi"))
            if n and n != a:
                links[(a, n)].add("MED")
            else:
                unresolved.append(target)
        s["unresolved_target_pmids"] = unresolved
        for n in s["target_dois"]:
            links[(a, n)].add("Crossref")
    sources = [
        {"article_doi": a, "notice_doi": n, "via": sorted(sources)}
        for (a, n), sources in sorted(links.items())
    ]
    stamps = [r["time"] for r in log + list(cr.values())] or [now()]
    return {
        "schema": 1,
        "meta": {
            "query": label,
            "mode": "pairs",
            "origin": "article_doi",
            "n_notices": len({n for a, n in links}),
            "first_utc": min(stamps),
            "retrieved_utc": max(stamps),
            "seed_count": len(candidates),
        },
        "requests": log,
        "med": med,
        "pairs": [list(k) for k in sorted(links)],
        "crossref": cr,
        "seeds": candidates,
        "discovery": sources,
    }


def follow(path, cache):
    seeds = read_seeds(path)
    cache = Path(cache)
    cache.mkdir(parents=True, exist_ok=True)
    log = []
    med = lookup(seeds, cache, log)
    cr = grouped(seeds, cache)
    candidates = article_candidates(seeds, med, cr)
    targets = sorted({v for s in candidates for v in s["target_pmids"]})
    for i in range(0, len(targets), 35):
        batch = targets[i : i + 35]
        query = "SRC:MED AND (" + " OR ".join("EXT_ID:" + k for k in batch) + ")"
        med.update({r["pmid"]: r for r in search(query, cache, log) if r["pmid"] in batch})
    nids = {doi(med.get(t, {}).get("doi")) for t in targets} - {""}
    nids.update(v for s in candidates for v in s["target_dois"])
    # Repeat exact DOI lookup even for known PMIDs to expose non-unique mappings.
    med.update(lookup(sorted(nids - set(seeds)), cache, log))
    cr.update(grouped(nids - set(seeds), cache))
    return assemble(candidates, med, cr, log, "Candidate updates discovered from article DOIs")
