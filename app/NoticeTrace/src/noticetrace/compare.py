"""Pair-preserving, within-snapshot comparisons of extraction rules."""

from collections import Counter

from .audit import MISSING, TYPES
from .collect import doi

RULES = ("literal", "first", "standard", "with_addendum", "any_type", "any_target")
COLUMNS = (
    "article_pmid",
    "notice_pmid",
    "article_doi",
    "notice_doi",
    "side",
    "state",
    "first_doi",
    "first_type",
    "n_entries",
    "n_targets",
    *RULES,
)


def rule_flags(entries, expected):
    """Return string 0/1 indicators to keep missing comparisons explicit in CSV."""
    edges = [(doi(r.get("DOI")), str(r.get("type") or "").strip().lower()) for r in entries]
    matching = {kind for target, kind in edges if target == expected}
    return dict(
        n_entries=str(len(edges)),
        n_targets=str(len({d for d, _ in edges if d})),
        literal=str(int("correction" in matching)),
        first=str(int(bool(edges) and edges[0][0] == expected and edges[0][1] in TYPES)),
        standard=str(int(bool(matching & TYPES))),
        with_addendum=str(int(bool(matching & (TYPES | {"addendum"})))),
        any_type=str(int(bool(matching))),
        any_target=str(int(any(d and k in TYPES for d, k in edges))),
    )


def compare(snapshot, rows):
    rows = list(rows)
    output, totals = [], {}
    fields = ["article_pmid", "notice_pmid", "article_doi", "notice_doi"]
    for side, other, name in (
        ("article", "notice", "updated-by"),
        ("notice", "article", "update-to"),
    ):
        counts = Counter()
        for row in rows:
            state = row["cr_" + side]
            item = {k: row[k] for k in fields}
            item.update(side=side, state=state)
            if state not in MISSING:
                record = snapshot["crossref"][row[side + "_doi"]]
                first = record[name][0] if record[name] else {}
                item.update(
                    first_doi=str(first.get("DOI") or ""), first_type=str(first.get("type") or "")
                )
                flags = rule_flags(record[name], row[other + "_doi"])
                if (flags["standard"] == "1") != (state == "match"):
                    raise ValueError("Rule comparison differs from the primary matcher")
                item.update(flags)
                counts["assessable"] += 1
                counts.update({k: int(flags[k]) for k in RULES})
                counts["multiple_targets"] += int(int(flags["n_targets"]) > 1)
                counts["other_target_only"] += int(
                    flags["standard"] == "0" and flags["any_target"] == "1"
                )
            else:
                item.update(
                    {k: "" for k in (*RULES, "n_entries", "n_targets", "first_doi", "first_type")}
                )
            output.append(item)
        totals[side] = {
            k: counts[k] for k in (*RULES, "assessable", "multiple_targets", "other_target_only")
        }
    return output, totals


def seeds_table(snapshot):
    """One row per input article DOI, even where the pair table is empty."""
    index = Counter(r["article_doi"] for r in snapshot["discovery"])
    result = []
    for s in snapshot["seeds"]:
        a = s["article_doi"]
        result.append(
            dict(
                article_doi=a,
                article_pmid=s["article_pmid"],
                med_records=str(s["med_matches"]),
                cr_usable=str(s["cr_usable"]),
                med_targets=";".join(s["target_pmids"]),
                cr_targets=";".join(s["target_dois"]),
                unresolved_pmids=";".join(s["unresolved_target_pmids"]),
                candidate_pairs=str(index[a]),
            )
        )
    return result


def other_updates(snapshot):
    """Preserve every out-of-scope or malformed Crossref update on a seed article."""
    for seed in snapshot["seeds"]:
        a = seed["article_doi"]
        record = snapshot["crossref"].get(a, {})
        if not seed.get("cr_usable", True):
            continue
        for r in record.get("updated-by", []) or []:
            target = doi(r.get("DOI"))
            kind = str(r.get("type") or "").strip().lower()
            if kind not in TYPES or not target or target == a:
                yield {
                    "article_doi": a,
                    "target_doi": str(r.get("DOI") or ""),
                    "update_type": kind,
                    "source": str(r.get("source") or ""),
                    "reason": "outside_type_set" if kind not in TYPES else "check_target",
                }
