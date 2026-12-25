"""Deterministic offline pair audit. No service calls or title matching."""

from collections import Counter, defaultdict

from .collect import doi

TYPES = frozenset({"correction", "erratum", "corrigendum"})
MISSING = {"unresolved", "unavailable"}
ENDPOINTS = ("epmc_article", "epmc_notice", "cr_article", "cr_notice")
FIELDS = (
    "article_pmid",
    "notice_pmid",
    "article_doi",
    "notice_doi",
    "journal",
    "date",
    *ENDPOINTS,
    "pair_class",
    "cr_article_targets",
    "cr_article_types",
    "cr_notice_targets",
    "cr_notice_types",
    "cr_article_sources",
    "cr_notice_sources",
    "cr_article_status",
    "cr_notice_status",
    "note",
)


def med_status(rec, target, direction):
    if not target:
        return "unresolved"
    if not rec:
        return "unavailable"
    rels = [r for r in rec["relations"] if r["type"] == direction and r["source"] == "MED"]
    if any(str(r["id"]) == target for r in rels):
        return "match"
    if any(r["source"] == "MED" and str(r["id"]) == target for r in rec["relations"]):
        return "other_type"
    if any(not str(r["id"]).isdigit() for r in rels):
        return "unresolved"
    return "other_target" if rels else "absent"


def cr_status(record, identifier, target, key):
    if not identifier or not target or identifier == target:
        return "unresolved"
    if (
        not record
        or record.get("status") != 200
        or doi(record.get("DOI")) != identifier
        or not isinstance(record.get(key), list)
    ):
        return "unavailable"
    rels = record[key]
    if not all(isinstance(r, dict) for r in rels):
        return "unavailable"
    exact = [r for r in rels if doi(r.get("DOI")) == target]
    if any(str(r.get("type", "")).strip().lower() in TYPES for r in exact):
        return "match"
    if any(not str(r.get("type") or "").strip() for r in exact):
        return "unresolved"
    if exact:
        return "other_type"
    if any(not doi(r.get("DOI")) for r in rels):
        return "unresolved"
    return "other_target" if rels else "absent"


def classify(article, notice):
    if article in MISSING or notice in MISSING:
        return "unassessable"
    return {
        (True, True): "both",
        (True, False): "article_only",
        (False, True): "notice_only",
        (False, False): "neither",
    }[article == "match", notice == "match"]


def frames(snapshot):
    """Yield ordered candidates. No PMID guesses from free-text citations."""
    if snapshot["meta"].get("mode") == "pairs":
        lookup = defaultdict(list)
        for pmid, rec in snapshot["med"].items():
            if rec.get("pmid") != pmid or not pmid.isdigit():
                raise ValueError("Inconsistent MED mapping")
            lookup[doi(rec["doi"])].append(rec)
        for a, n in sorted({tuple(pair) for pair in snapshot["pairs"]}):
            if not a or not n or a == n or doi(a) != a or doi(n) != n:
                raise ValueError("Expected two different normalized DOIs")
            aa = lookup[a][0] if len(lookup[a]) == 1 else {}
            nn = lookup[n][0] if len(lookup[n]) == 1 else {}
            msg = [
                f"{role} MED records={len(lookup[d])}"
                for role, d in (("article", a), ("notice", n))
                if len(lookup[d]) != 1
            ]
            yield aa, nn, a, n, ", ".join(msg)
        return
    for key, notice in sorted(snapshot["notices"].items()):
        if key != notice["pmid"]:
            raise ValueError("Inconsistent notice PMID")
        targets = sorted(
            {
                str(r["id"])
                for r in notice["relations"]
                if r["source"] == "MED" and r["type"] == "Erratum for" and str(r["id"]).isdigit()
            }
        )
        for target in targets or [""]:
            article = snapshot["articles"].get(target, {})
            if article and article["pmid"] != target:
                raise ValueError("Inconsistent article PMID")
            msg = ""
            if not target:
                msg = "No MED Erratum for PMID"
            elif not article:
                msg = "Target PMID not returned"
                article = {"pmid": target}
            yield article, notice, doi(article.get("doi")), doi(notice["doi"]), msg


def audit(snapshot, *, canonical_order=False):
    if snapshot.get("schema") != 1:
        raise ValueError("Unsupported snapshot schema")
    rows, excluded = [], []
    for art, notice, a, n, msg in frames(snapshot):
        ap, np = art.get("pmid", ""), notice.get("pmid", "")
        if snapshot["meta"].get("mode") != "pairs" and not ap:
            excluded.append({"notice_pmid": np, "notice_doi": n, "reason": msg})
            continue
        row = dict(
            article_pmid=ap,
            notice_pmid=np,
            article_doi=a,
            notice_doi=n,
            journal=notice.get("journal", ""),
            date=notice.get("date", ""),
            note=msg,
        )
        if not a or not n or a == n:
            row["note"] = msg or "Missing, invalid or identical DOI"
        if snapshot["meta"].get("mode") == "pairs" and not (ap and np):
            row["epmc_article"] = row["epmc_notice"] = "unresolved"
        else:
            row["epmc_article"] = med_status(art if "relations" in art else None, np, "Erratum in")
            row["epmc_notice"] = med_status(notice, ap, "Erratum for")
        for prefix, identifier, target, field in (
            ("cr_article", a, n, "updated-by"),
            ("cr_notice", n, a, "update-to"),
        ):
            rec = snapshot["crossref"].get(identifier, {})
            row[prefix] = cr_status(rec, identifier, target, field)
            row[prefix + "_status"] = str(rec.get("status", ""))
            ordered = rec.get(field) or []
            if not isinstance(ordered, list) or not all(isinstance(r, dict) for r in ordered):
                ordered = []
            # Keep provider order in the report. Normalize only when comparing snapshots.
            if canonical_order:
                ordered = sorted(
                    ordered,
                    key=lambda r: tuple(str(r.get(key) or "") for key in ("DOI", "type", "source")),
                )
            for attr, k in (("targets", "DOI"), ("types", "type"), ("sources", "source")):
                row[prefix + "_" + attr] = ";".join(str(r.get(k) or "") for r in ordered)
        row["pair_class"] = classify(row["cr_article"], row["cr_notice"])
        rows.append(row)
    return rows, excluded


def summarize(rows, excluded):
    return {
        "n_pairs": len(rows),
        "excluded_notices": len(excluded),
        "distinct_journal_abbreviations": len({r["journal"] for r in rows} - {""}),
        "counts": {k: dict(Counter(row[k] for row in rows)) for k in (*ENDPOINTS, "pair_class")},
        "paired_epmc_matches": sum(r["epmc_article"] == r["epmc_notice"] == "match" for r in rows),
        "paired_cr_assessable": sum(r["pair_class"] != "unassessable" for r in rows),
    }


def changes(before, after):
    """Compare like frames, keyed by the original sampling identifiers."""
    mode = before["meta"].get("mode", "med")
    if mode != after["meta"].get("mode", "med"):
        raise ValueError("Different frame types")
    keys = ("article_doi", "notice_doi") if mode == "pairs" else ("article_pmid", "notice_pmid")

    def index(data):
        return {tuple(r[k] for k in keys): r for r in audit(data, canonical_order=True)[0]}

    old, new = index(before), index(after)
    for key in sorted(set(old) | set(new)):
        if key not in old or key not in new:
            yield {
                **dict(zip(keys, key)),
                "field": "in_frame",
                "before": key in old,
                "after": key in new,
            }
        else:
            for field in FIELDS:
                if old[key][field] != new[key][field]:
                    yield {
                        **dict(zip(keys, key)),
                        "field": field,
                        "before": old[key][field],
                        "after": new[key][field],
                    }
