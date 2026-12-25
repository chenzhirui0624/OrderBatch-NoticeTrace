"""Earlier publisher visibility observations versus current article-only target counts.

Run offline with no arguments to validate published results. To re-run the independent
comparator use --checkout /trusted/citecheck/tree. Use --rows file.csv for the join.
No target identity is imputed from a number printed on an earlier web page.
"""

import argparse
import csv
import json
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

from compare_citecheck import COMMIT, EX, load_classifier, readout
from order_check import reverse
from visibility_input import CREDIT, MULTI, OUT

from noticetrace.audit import TYPES
from noticetrace.collect import doi
from noticetrace.evaluate import checked_routes, orphan_links
from noticetrace.follow import article_candidates, read_seeds

ROOT = Path(__file__).resolve().parent
CMP = ROOT / "visibility_comparator.json"
EXPECTED = ROOT / "visibility_totals.json"
SOURCE = OUT / "visibility.csv"
EXPLICIT = {"yes, two": 2, "yes, three": 3}
METHODS = ("crossref", "med", "union")


def read(f):
    return json.loads(f.read_text(encoding="utf-8"))


def tab(f):
    with f.open(encoding="utf-8-sig", newline="") as s:
        return list(csv.DictReader(s))


def dump(f, v):
    content = json.dumps(v, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    with f.open("x", encoding="utf-8") as fp:
        fp.write(content)


def require(flag, what):
    if not flag:
        raise ValueError(what)


def old_inputs():
    files = sorted(
        p
        for p in EX.glob("*/follow.json")
        if p.parent != OUT and p.parent.name not in {"captions", "digest"}
    ) + [
        EX / "frontiers/title_follow.json",
        EX / "follow.json",
    ]
    pilots = {r["article_doi"] for r in tab(EX / "external.csv")}
    frames = {}
    for f in files:
        key = str(f.relative_to(EX).as_posix())
        ds = read(f)
        all_seeds = {r["article_doi"] for r in ds["seeds"]}
        frames[key] = all_seeds
    require(len(pilots) == 32 and pilots <= frames["follow.json"], "One earlier pilot is nested")
    frames["earlier_32"] = pilots
    for name in ("replication", "challenge"):
        from noticetrace.jats import extract_directory

        q = extract_directory(EX / name / "xml")
        # Retain the article side only. The documents are not assumed to be corrections.
        frames[name + "/xml"] = {r["article_doi"] for r in q[1]}
    return frames


def records():
    prior = tab(SOURCE)
    base = read(OUT / "follow.json")
    seeds, links = checked_routes(base)
    inputs = [r["article_doi"] for r in prior]
    ref = [{"article_doi": r["article_doi"], "notice_doi": r["notice_doi"]} for r in prior]
    require(
        len(prior) == len(seeds) == 3177
        and inputs == sorted(seeds) == read_seeds(OUT / "origins.txt"),
        "Expected 3177 rows in each list",
    )
    require(
        tab(OUT / "reference.csv") == ref and base["meta"]["query"] == CREDIT,
        "Reference identifiers or attribution changed",
    )
    require(
        sum(r["published_visibility"] in MULTI for r in prior) == 153
        and sum(r["reference_label"] == "Addendum" for r in prior) == 12,
        "Visibility data mismatch",
    )
    return prior, base, seeds, links


def selections(s, base):
    return {
        a: {k: base["crossref"][a][k] for k in ("DOI", "updated-by")}
        for a, z in s.items()
        if z["cr_usable"]
    }


def run_comparator(checkout):
    _, base, seeds, _ = records()
    rows = selections(seeds, base)
    fc = load_classifier(checkout)
    original = readout(fc, rows)
    again = readout(fc, reverse(rows))
    # Retain only the per-code outputs. The external implementation is not bundled.
    return {"commit": COMMIT, "count": len(rows), "original": original, "reverse": again}


def joined():
    prior, base, seeds, links = records()
    ordered = selections(seeds, base)
    a2 = article_candidates(
        list(ordered), {}, {a: dict(r, status=200) for a, r in reverse(ordered).items()}
    )
    require(
        all(t["target_dois"] == seeds[t["article_doi"]]["target_dois"] for t in a2),
        "Target order changed result",
    )
    choices = read(CMP)
    original = choices["original"]
    backward = choices["reverse"]
    require(
        choices["commit"] == COMMIT
        and choices["count"] == len(ordered)
        and set(original) | set(backward) <= set(ordered),
        "Unexpected comparison inputs",
    )
    prior_sets = old_inputs()
    old = set().union(*prior_sets.values())
    rows = []
    cr = defaultdict(set)
    med = defaultdict(set)
    for (a, n), v in links.items():
        if "Crossref" in v:
            cr[a].add(n)
        if "MED" in v:
            med[a].add(n)
    for row in prior:
        a = row["article_doi"]
        label = row["published_visibility"]
        s = seeds[a]
        require(cr[a] == set(s["target_dois"]), "Projection mismatch")
        extra = {
            doi(v.get("DOI"))
            for v in ordered.get(a, {}).get("updated-by", [])
            if str(v.get("type", "")).lower().strip() == "addendum"
        } - {a, ""}
        visible = EXPLICIT.get(label)
        current = cr[a] | med[a]
        values = dict(
            **row,
            prior_overlap=int(a in old),
            earlier_32=int(a in prior_sets["earlier_32"]),
            explicit=visible or "",
            published_multiple=int(label in MULTI),
            med_matches=s["med_matches"],
            unresolved=len(s["unresolved_target_pmids"]),
            orphan=orphan_links(base, s),
            crossref_usable=int(s["cr_usable"]),
            common=len(cr[a] & med[a]),
            addendum=len(extra),
            single=original.get(a, ""),
            reversed=backward.get(a, ""),
            changed=int(original.get(a) != backward.get(a)),
            single_reference=int(original.get(a) == row["notice_doi"]),
            reversed_reference=int(backward.get(a) == row["notice_doi"]),
        )
        if visible:
            values["count_comparison"] = (
                "equal"
                if len(current) == visible
                else ("fewer" if len(current) < visible else "more")
            )
        else:
            values["count_comparison"] = "unspecified"
        for k, z in [("crossref", cr[a]), ("med", med[a]), ("union", current)]:
            values[k] = len(z)
            values[k + "_reference"] = int(row["notice_doi"] in z)
            if k != "union":
                values[k + "_dois"] = " | ".join(sorted(z))
        rows.append(values)
    return rows, {k: len(set(seeds) & v) for k, v in prior_sets.items()}


def describe(rows):
    def counts(y, k):
        return [sum(min(3, r[k]) == j for r in y) for j in range(4)]

    def group(k):
        sub = [r for r in rows if r["published_multiple"]]
        matches = [r for r in sub if r["explicit"]]
        return dict(
            n=sum(r[k] for r in rows),
            alerts=sum(r[k] > 0 for r in rows),
            exact=sum(r[k + "_reference"] for r in rows),
            multiple=sum(r[k] > 1 for r in rows),
            among_marked=counts(sub, k),
            marked_exact=sum(r[k + "_reference"] for r in sub),
            marked_two_plus=sum(r[k] > 1 for r in sub),
            count_diff=dict(
                Counter(
                    "equal"
                    if r[k] == r["explicit"]
                    else ("fewer" if r[k] < r["explicit"] else "more")
                    for r in matches
                )
            ),
            by_label={
                v: counts([r for r in rows if r["published_visibility"] == v], k)
                for v in sorted({r["published_visibility"] for r in rows})
            },
        )

    return dict(
        papers=len(rows),
        label_counts=dict(Counter(x["published_visibility"] for x in rows)),
        marked=sum(x["published_multiple"] for x in rows),
        explicit=sum(bool(x["explicit"]) for x in rows),
        crossref_unavailable=sum(not x["crossref_usable"] for x in rows),
        med_cardinality=dict(Counter(str(x["med_matches"]) for x in rows)),
        unresolved=sum(x["unresolved"] for x in rows),
        orphan=sum(x["orphan"] for x in rows),
        routes={k: group(k) for k in METHODS},
        single_alerts=sum(bool(r["single"]) for r in rows),
        single_exact=sum(r["single_reference"] for r in rows),
        reversed_exact=sum(r["reversed_reference"] for r in rows),
        changed=sum(x["changed"] for x in rows),
        alert_difference=sum(bool(r["single"]) != bool(r["crossref"]) for r in rows),
        with_extra_addendum=sum(x["addendum"] > 0 for x in rows),
        both_two_or_more=sum(
            r["crossref"] >= 2 and r["med"] >= 2 and r["published_multiple"] for r in rows
        ),
        neither_but_union=sum(
            r["crossref"] < 2 and r["med"] < 2 and r["union"] >= 2 and r["published_multiple"]
            for r in rows
        ),
    )


def verify():
    data, overlap = joined()
    result = {
        "attribution": CREDIT,
        "types": sorted(TYPES),
        "overlap_by_frame": overlap,
        "digests": {
            p.name: sha256(p.read_bytes()).hexdigest()
            for p in [*sorted(OUT.glob("*")), CMP]
            if p.suffix in (".csv", ".json", ".txt")
        },
    }
    for key, rows in [
        ("full", data),
        ("no_addenda", [r for r in data if r["reference_label"] != "Addendum"]),
        ("new_articles", [r for r in data if not r["prior_overlap"]]),
        ("marked", [r for r in data if r["published_multiple"]]),
    ]:
        result[key] = describe(rows)
    return result, data


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--checkout", type=Path)
    p.add_argument("--rows", type=Path)
    args = p.parse_args()
    if args.checkout:
        regenerated = run_comparator(args.checkout)
        if not CMP.exists():
            dump(CMP, regenerated)
        require(read(CMP) == regenerated, "Comparator output changed")
    result, rows = verify()
    require(read(EXPECTED) == result, "Earlier publisher and current retrieval results changed")
    if args.rows:
        with args.rows.open("x", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    print("Prior publisher observations", result["full"]["label_counts"])
    print(
        "At least two DOI targets for 153 labelled papers",
        {m: v["marked_two_plus"] for m, v in result["full"]["routes"].items()},
    )
