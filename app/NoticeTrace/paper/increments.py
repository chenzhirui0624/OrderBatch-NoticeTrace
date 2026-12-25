"""Offline decomposition of reference recovery and worklist size. See increment_plan.md."""

import csv
import json
import sys
from collections import Counter
from pathlib import Path


def breakdown(code, public):
    from noticetrace.audit import TYPES, audit
    from noticetrace.collect import doi

    snapshot = json.loads(
        (code / "examples/visibility/follow.json").read_text(encoding="utf8")
    )
    pairs = {(r["article_doi"], r["notice_doi"]): r for r in audit(snapshot)[0]}
    assert len(pairs) == 3407
    data = []
    for s in public:
        a = s["article_doi"]
        rec = snapshot["crossref"][a]
        entries = [
            doi(t.get("DOI"))
            for t in rec.get("updated-by", [])
            if t.get("type", "").strip().lower() in TYPES
            and doi(t.get("DOI")) not in ("", a)
        ]
        order = list(dict.fromkeys(entries))
        rev = list(dict.fromkeys(reversed(entries)))
        assert (
            sorted(order)
            == sorted(rev)
            == (s["crossref_dois"].split(" | ") if order else [])
        )
        assert (
            len(order) == s["crossref"] and (order[0] if order else "") == s["single"]
        )
        assert (rev[0] if rev else "") == s["reversed"]
        for pos, n in enumerate(order, 1):
            row = pairs[a, n]
            assert row["cr_article"] == "match"
            cr = row["cr_notice"] == "match"
            med = row["epmc_article"] == row["epmc_notice"] == "match"
            data.append(
                dict(
                    article_doi=a,
                    notice_doi=n,
                    received=pos,
                    reversed=rev.index(n) + 1,
                    specified=int(n == s["notice_doi"]),
                    earlier_multiple=s["published_multiple"],
                    reverse_crossref=row["cr_notice"],
                    med_forward=row["epmc_article"],
                    med_reverse=row["epmc_notice"],
                    reciprocal_crossref=int(cr),
                    reciprocal_med=int(med),
                    reciprocal_both=int(cr and med),
                )
            )
    assert len(data) == len({(r["article_doi"], r["notice_doi"]) for r in data}) == 3397
    results = []
    for key in ["received", "reversed"]:
        counts = [
            (k, len(g), sum(r["specified"] for r in g))
            for k in range(1, 5)
            for g in [[t for t in data if t[key] <= k]]
        ]
        budget = json.loads((code / "validation/sql_totals.json").read_text())[
            "budget"
        ]["visibility"]["limits"]
        assert counts == [(t["cap"], t["candidates"], t[key]) for t in budget]
        for group, rows in [
            ("first", [r for r in data if r[key] == 1]),
            ("second", [r for r in data if r[key] == 2]),
            ("later", [r for r in data if r[key] >= 3]),
            ("added", [r for r in data if r[key] > 1]),
            ("added_specified", [r for r in data if r[key] > 1 and r["specified"]]),
            ("added_unlisted", [r for r in data if r[key] > 1 and not r["specified"]]),
            ("all", data),
        ]:
            count = lambda field: sum(r[field] for r in rows)
            med = Counter(r["med_forward"] for r in rows)
            results.append(
                dict(
                    order=key,
                    category=group,
                    pairs=len(rows),
                    papers=len({r["article_doi"] for r in rows}),
                    notices=len({r["notice_doi"] for r in rows}),
                    specified=count("specified"),
                    papers_marked_multiple=len(
                        {r["article_doi"] for r in rows if r["earlier_multiple"]}
                    ),
                    reciprocal_crossref=count("reciprocal_crossref"),
                    reciprocal_med=count("reciprocal_med"),
                    reciprocal_both=count("reciprocal_both"),
                    med_unresolved=med["unresolved"],
                    cr_unavailable=sum(
                        r["reverse_crossref"] == "unavailable" for r in rows
                    ),
                )
            )
    return [r for r in data if r["received"] > 1], results


def write(code, dest):
    sys.path[:0] = [str(code / "src"), str(code / "validation")]
    from visibility_check import verify

    rows, totals = breakdown(code, verify()[1])
    for file, items in [("Added_pairs.csv", rows), ("Added_summary.csv", totals)]:
        with (dest / file).open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=items[0].keys())
            w.writeheader()
            w.writerows(items)


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    out = Path(sys.argv[2])
    out.mkdir(exist_ok=True, parents=True)
    write(root, out)
