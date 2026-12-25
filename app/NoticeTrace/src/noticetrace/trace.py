"""Compare explicitly keyed values in passages and notices. No text interpretation."""

import re
from datetime import date
from decimal import Decimal

from .desk import COLUMNS as BASE
from .desk import _article, _day, _read, queue, sources

COLUMNS = (
    *BASE,
    "edition",
    "quantity",
    "unit",
    "value",
    "notice_unit",
    "before",
    "after",
    "match",
    "companion_count",
    "timing",
    "edition_minus_notice_days",
)
COMPARISONS = (
    "prior",
    "revised",
    "stable",
    "other_value",
    "unit_mismatch",
    "other_quantity",
    "unassessed",
)
TIMES = ("later_notice", "earlier_notice", "same_day", "unknown", "conflict")


def number(value):
    # No thousands separators, exponents, unit inference, rounding or binary conversion.
    if len(value) > 100 or not re.fullmatch(r"[+-]?[0-9]+(?:\.[0-9]+)?", value):
        raise ValueError("Use plain decimal numbers without thousands separators or exponents")
    return Decimal(value)


def timeline(row, edition):
    when = row["publisher_date"] or row["med_date"]
    if row["date_state"] == "conflict":
        return "conflict", ""
    if not (when and edition):
        return "unknown", ""
    lag = (date.fromisoformat(edition) - date.fromisoformat(when)).days
    return ("later_notice" if lag < 0 else "earlier_notice" if lag > 0 else "same_day"), str(lag)


def comparison(claim, values):
    if not values:
        return "unassessed", {}
    record = values.get(claim["quantity"])
    if not record:
        return "other_quantity", {}
    if record["unit"] != claim["unit"]:
        return "unit_mismatch", record
    x = number(claim["value"])
    prior = number(record["before"])
    revised = number(record["after"])
    if x == prior:
        return ("stable" if x == revised else "prior"), record
    return ("revised" if x == revised else "other_value"), record


def companion_counts(rows):
    """Count opposite-side mentions. Require a URL, a known edition day and an exact key."""
    keys = (
        "article_doi",
        "outlet",
        "item_url",
        "published",
        "edition",
        "notice_doi",
        "quantity",
        "unit",
    )
    opposite = {"prior": "revised", "revised": "prior"}
    counts = {}

    def key(r):
        return tuple(r[k] for k in keys)

    for r in rows:
        k = key(r), r["match"]
        counts[k] = counts.get(k, 0) + 1
    for r in rows:
        m = opposite.get(r["match"])
        r["companion_count"] = (
            str(counts.get((key(r), m), 0)) if m and r["item_url"] and r["edition"] else ""
        )


def compare_values(snapshot, items_path, events_path, values_path):
    items = sources(items_path)
    claims = {}
    for r in _read(items_path, ("item_id", "quantity", "unit", "value")):
        day = _day(r.get("edition", ""))
        issued = r.get("published", "")
        if issued and day and day < issued:
            raise ValueError("Edition date precedes first publication")
        number(r["value"])
        claims[r["item_id"]] = dict(
            edition=day, quantity=r["quantity"], unit=r["unit"], value=r["value"]
        )
    pairs = queue(snapshot, items, events_path)
    changes = {}
    valid = {(p["article_doi"], p["notice_doi"]) for p in pairs}
    for r in _read(
        values_path, ("article_doi", "notice_doi", "quantity", "unit", "before", "after")
    ):
        pair = (_article(r["article_doi"]), _article(r["notice_doi"]))
        if pair not in valid:
            raise ValueError("Value record has no matching candidate or local event")
        group = changes.setdefault(pair, {})
        if r["quantity"] in group:
            raise ValueError("Duplicate quantity within a notice")
        number(r["before"])
        number(r["after"])
        group[r["quantity"]] = r
    result = []
    for p in pairs:
        claim = claims[p["item_id"]]
        pair = (p["article_doi"], p["notice_doi"])
        match, record = comparison(claim, changes.get(pair))
        timing, lag = timeline(p, claim["edition"])
        result.append(
            dict(
                **p,
                **claim,
                notice_unit=record.get("unit", ""),
                before=record.get("before", ""),
                after=record.get("after", ""),
                match=match,
                timing=timing,
                edition_minus_notice_days=lag,
            )
        )
    companion_counts(result)
    return result
