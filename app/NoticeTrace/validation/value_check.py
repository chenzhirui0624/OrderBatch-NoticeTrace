"""A deterministic synthetic test of CSV joins, exact values and dated co-occurrence.

Generated rows are kept in a temporary folder. No additional news observations.
"""

import csv
import json
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from mentions_input import require

from noticetrace.follow import article_candidates, assemble
from noticetrace.trace import compare_values

EXPECTED = Path(__file__).with_name("value_totals.json")
DAYS = ["", "2024-02-28", "2024-02-29", "2024-03-01", "2024-03-02"]
PROFILES = ("one", "split", "two", "local", "none")
MEASURES = [
    ("change", "m", "-0.0"),
    ("change", "m", "+0.100"),
    ("change", "m", "0.101"),
    ("change", "cm", "10"),
    ("stable", "%", "-2.0"),
    ("stable", "%", "2"),
    ("integer", "count", "9007199254740992"),
    ("integer", "count", "9007199254740993"),
    ("other", "m", "0"),
    ("integer", "cases", "9007199254740993"),
]
FIRST = {"change": ("m", "0", "0.1"), "stable": ("%", "-2", "-2.00")}
SECOND = {"integer": ("count", "9007199254740992", "9007199254740993")}
OUTLETS = ["", "https://sample.invalid/one", "https://sample.invalid/two"]
DATES = ["", DAYS[2], DAYS[3]]
OPPOSITE = {"prior": "revised", "revised": "prior"}


def write(path, records):
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(records)


def day(edition, published_date, index_date):
    if published_date and index_date and published_date != index_date:
        return "conflict", ""
    ref = published_date or index_date
    if not edition or not ref:
        return "unknown", ""
    diff = DAYS.index(edition) - DAYS.index(ref)
    state = {-1: "later_notice", 0: "same_day", 1: "earlier_notice"}
    return state[(diff > 0) - (diff < 0)], str(diff)


def compare(observed, key, unit, change):
    if not change:
        return "unassessed"
    if key not in change:
        return "other_quantity"
    actual, before, after = change[key]
    if actual != unit:
        return "unit_mismatch"
    pattern = (Fraction(observed) == Fraction(before), Fraction(observed) == Fraction(after))
    return {
        (True, True): "stable",
        (True, False): "prior",
        (False, True): "revised",
        (False, False): "other_value",
    }[pattern]


def cases():
    articles = []
    med = {}
    crossref = {}
    items = []
    events = []
    values = []
    expected = {}
    groups = defaultdict(list)

    def record(identifier, day=""):
        return dict(doi=identifier, date=day, journal="Synthetic", relations=[])

    for i, (profile, pub) in enumerate(product(PROFILES, DATES)):
        a = f"10.5555/example-{i:02}"
        articles.append(a)
        id0 = str(100 + 3 * i)
        med[id0] = dict(record(a), pmid=id0)
        cr = dict(DOI=a, time="2026-01-01", status=200)
        cr["updated-by"] = []
        crossref[a] = cr
        targets = {}
        if profile != "none":
            targets[a + ".1"] = (FIRST, DAYS[2] if profile in ("one", "split") else "")
        if profile == "split":
            targets[a + ".2"] = (SECOND, "")
        if profile == "two":
            targets[a + ".2"] = ({}, "")
        for j, (n, (change, date)) in enumerate(targets.items(), 1):
            if date:
                pmid = str(int(id0) + j)
                med[pmid] = dict(record(n, date), pmid=pmid)
                med[id0]["relations"].append({"source": "MED", "type": "Erratum in", "id": pmid})
            if profile == "two" or profile == "split" and j == 2:
                cr["updated-by"].append(dict(type="erratum", DOI=n))
            if pub or profile == "local":
                events.append(dict(article_doi=a, notice_doi=n, notice_date=pub))
            for field, (unit, before, after) in change.items():
                values.append(
                    dict(
                        article_doi=a,
                        notice_doi=n,
                        quantity=field,
                        unit=unit,
                        before=before,
                        after=after,
                    )
                )
        for url, edition, issued, (field, unit, x) in product(
            OUTLETS, DAYS, ["", "2024-02-27"], MEASURES
        ):
            # After the first grid run, add cases with only one side present on one URL.
            if url.endswith("/two") and x in ("+0.100", "9007199254740992"):
                x = "123.456"
            item = f"I{len(items):04}"
            items.append(
                dict(
                    item_id=item,
                    item_url=url,
                    article_doi=a,
                    outlet="Example",
                    published=issued,
                    edition=edition,
                    quantity=field,
                    unit=unit,
                    value=x,
                    locator="Artificial",
                )
            )
            for notice, (spec, index_date) in (targets or {"": ({}, "")}).items():
                match = compare(x, field, unit, spec)
                timing, lag = day(edition, pub if notice else "", index_date)
                k = (item, notice)
                expected[k] = (match, timing, lag, "")
                if url and edition and match in OPPOSITE:
                    groups[a, notice, url, edition, issued, field, unit].append(k)
    for cluster in groups.values():
        for k in cluster:
            opposite = OPPOSITE[expected[k][0]]
            expected[k] = (*expected[k][:3], str(sum(expected[j][0] == opposite for j in cluster)))
    return articles, med, crossref, items, events, values, expected


def check():
    keys, med, cr, items, events, values, expected = cases()
    counts = Counter(k[0] for k in expected.values())
    times = Counter(k[1] for k in expected.values())
    with TemporaryDirectory() as temp:
        base = Path(temp)

        def solve():
            snap = assemble(
                article_candidates(keys, med, cr), med, cr, [], "Artificial records only"
            )
            files = [base / n for n in ("items.csv", "events.csv", "values.csv")]
            for p, source in zip(files, (items, events, values)):
                write(p, source)
            result = compare_values(snap, *files)
            require(len(result) == len(expected), "Wrong number of combinations")
            return {
                (r["item_id"], r["notice_doi"]): (
                    r["match"],
                    r["timing"],
                    r["edition_minus_notice_days"],
                    r["companion_count"],
                )
                for r in result
            }

        actual = solve()
        require(actual == expected, "Value, date or companion disagreement")
        for rows in (items, events, values):
            rows.reverse()
        for record in cr.values():
            record["updated-by"].reverse()
        require(solve() == expected, "Order dependency in the comparison")
        for v in values:
            v["before"], v["after"] = v["after"], v["before"]
        flipped = {k: (OPPOSITE.get(v[0], v[0]), *v[1:]) for k, v in expected.items()}
        require(solve() == flipped, "Side swap failed")
    return dict(
        synthetic=True,
        profiles=len(keys),
        items=len(items),
        rows=len(expected),
        blank_notice=sum(not k[1] for k in expected),
        matches=dict(counts),
        timing=dict(times),
        comparable_companion=sum(bool(v[3]) for v in expected.values()),
        with_companion=sum(v[3] == "1" for v in expected.values()),
        changes_under_reversal=sum(v != flipped[k] for k, v in expected.items()),
        permuted_unchanged=True,
    )


if __name__ == "__main__":
    results = check()
    require(
        results == json.loads(EXPECTED.read_text(encoding="utf-8")),
        "Synthetic test results changed",
    )
    print(json.dumps(results, indent=2, sort_keys=True))
