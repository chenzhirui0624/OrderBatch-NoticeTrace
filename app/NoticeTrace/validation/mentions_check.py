"""Check externally coded story rows without assuming a historical anchor target.

No requests. Only the checked-in projections are required. Optionally supply the
original Dataverse file(s) to reconstruct and compare all seven selected fields.
"""

import argparse
import csv
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

import pubmed_check
import sql_check
from mentions_input import BASE, project, require

from noticetrace.mentions import coverage

EXPECTED = Path(__file__).with_name("mentions_totals.json")
PROMPTS = BASE.parent / "prompts"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def dump(folder, name, rows):
    folder.mkdir(exist_ok=True, parents=True)
    with (folder / name).open("x", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def xml_audit(snapshot, path):
    """Two representations of the same underlying index. Compare only numeric PMID edges."""
    view = read(path)
    records = view["records"]
    med = snapshot["med"]
    require(set(med) == set(records), "Unexpected record set")
    groups = sorted(med)
    require(
        [r["url"] for r in view["requests"]]
        == [pubmed_check.query(groups[i : i + 75]) for i in range(0, len(groups), 75)],
        "PMID batches differ",
    )
    require(sum(r["n_records"] for r in view["requests"]) == len(med), "Incorrect response counts")
    for k, row in med.items():
        require(
            [row["doi"].lower()] == [v.lower() for v in records[k]["doi"]],
            "Record DOI mismatch for " + k,
        )
        for term, name in pubmed_check.TERMS.items():
            expected = sorted(
                {
                    r["id"]
                    for r in row["relations"]
                    if r["source"] == "MED" and r["type"] == term and r["id"].isdigit()
                }
            )
            require(records[k][name] == expected, "Directed link mismatch for " + k)
    forward = {(a, b) for a, r in records.items() for b in r["ErratumIn"]}
    reverse = {(a, b) for b, r in records.items() for a in r["ErratumFor"]}
    require(forward == reverse, "Expected reciprocal numeric links in these snapshots")
    paths = {(med[a]["doi"].lower(), med[b]["doi"].lower()) for a, b in forward}
    require(
        paths
        == {
            (r["article_doi"], r["notice_doi"]) for r in snapshot["discovery"] if "MED" in r["via"]
        },
        "Source edges differ from lookup results",
    )
    return dict(
        records=len(records),
        reciprocal_pairs=len(paths),
        without_pmid=sum(len(r.get("ErratumIn_without_pmid", [])) for r in records.values()),
    )


def by_outlet(rows, name):
    def n(seq):
        return len({x["item_url"] for x in seq})

    used = [x for x in rows if x["mentioned"] == "1"]
    doi = [x for x in used if x["article_doi"]]
    alerts = [x for x in doi if int(x["candidates"])]
    return dict(
        outlet=name,
        stories=n(rows),
        mention_stories=n(used),
        mentions=len(used),
        doi_stories=n(doi),
        doi_mentions=len(doi),
        linked=sum(x["linked"] == "1" for x in doi),
        unlinked=sum(x["linked"] == "0" for x in doi),
        candidate_stories=n(alerts),
        candidates=len(alerts),
        unlinked_candidates=sum(x["linked"] == "0" for x in alerts),
    )


def compute(out=None):
    src = BASE / "coded.csv"
    snapshot = read(BASE / "lookup.json")
    rows, items, extras, targets, stats = coverage(src, snapshot=snapshot)
    cold = coverage(src)
    require(
        items == cold[1] and not extras and not stats["html_pages"],
        "Unexpected input or lookup change",
    )
    article_keys = {x["article_doi"] for x in items}
    require(
        sorted(article_keys)
        == (BASE / "origins.txt").read_text().splitlines()
        == sorted(x["article_doi"] for x in snapshot["seeds"]),
        "Different query sets",
    )
    earlier = sorted(BASE.parent.glob("**/*follow.json")) + [PROMPTS / "lookup.json"]
    old = {x["article_doi"] for p in earlier for x in read(p)["seeds"]}
    overlap = old & article_keys
    sql = {}
    sql_check.audit(BASE / "lookup.json", sql, {}, {})
    check = next(iter(sql.values()))
    require(
        check == dict(queries=451, crossref=12, med=23, union=23), "Different source-only lookup"
    )
    keyed = {r["item_id"]: r for r in rows}
    alerts = []
    pmid = {v["doi"].lower(): k for k, v in snapshot["med"].items()}
    for row in targets:
        if not row["notice_doi"]:
            continue
        base = keyed[row["item_id"]]
        a, b = row["article_doi"], row["notice_doi"]
        # These are MED date fields. Some dates are month-level or issue dates.
        alerts.append(
            dict(
                item_id=row["item_id"],
                outlet=row["outlet"],
                item_url=row["item_url"],
                story_date=row["published"],
                linked=base["linked"],
                article_doi=a,
                article_pmid=pmid[a],
                notice_doi=b,
                notice_pmid=pmid[b],
                via=row["route"],
                med_date_field=row["med_date"],
                field_relative_to_story=row["date_state"],
                earlier_sample=int(a in overlap),
            )
        )
    require(
        len(alerts)
        == len({r["notice_doi"] for r in alerts})
        == len({r["article_doi"] for r in alerts})
        == check["union"],
        "Unexpected candidate multiplicity",
    )
    hidden = [r for r in alerts if r["linked"] == "0"]
    require(
        {r["item_id"] for r in hidden} == {"F044", "F058", "F073", "F203"},
        "Unexpected unlinked rows",
    )
    require(
        not any(r["earlier_sample"] for r in hidden), "Unexpected prior overlap in unlinked group"
    )
    byfile = [
        by_outlet([x for x in rows if x["outlet"] == name], name)
        for name in sorted({r["outlet"] for r in rows})
    ]
    byfile.append(by_outlet(rows, "All outlets"))
    require(
        len(byfile) == 9 and all(r["stories"] == 50 for r in byfile[:-1]),
        "Unexpected outlet balance",
    )
    require(
        len(rows) == len(keyed) == 674
        and byfile[-1]["doi_mentions"] == 467
        and byfile[-1]["candidates"] == 23,
        "Study totals changed",
    )
    require(
        all(x["linked"] in ("0", "1") for x in rows if x["mentioned"] == "1"),
        "Unknown link status in published study",
    )
    linked = {x["article_doi"] for x in rows if x["article_doi"] and x["linked"] == "1"}
    absent = {x["article_doi"] for x in rows if x["article_doi"] and x["linked"] == "0"}
    unavailable = {r["article_doi"] for r in snapshot["seeds"] if not r["cr_usable"]}
    require(
        all(snapshot["crossref"][k]["status"] == 404 for k in unavailable),
        "Unexpected Crossref response",
    )
    summary = dict(
        coded_sha256=sha256(src.read_bytes()).hexdigest(),
        outlets=byfile,
        sample=stats,
        sql=check,
        news_xml=xml_audit(snapshot, BASE / "stories-xml.json"),
        editorial_xml=xml_audit(read(PROMPTS / "lookup.json"), PROMPTS / "editorial-xml.json"),
        queries=dict(
            prior_runs=len(earlier),
            overlap=len(overlap),
            after_exclusion=len(article_keys - overlap),
            alerts_retained=sum(1 - r["earlier_sample"] for r in alerts),
            crossref_404=len(unavailable),
            one_med=sum(r["med_matches"] == 1 for r in snapshot["seeds"]),
            distinct_linked=len(linked),
            distinct_unlinked=len(absent),
            shared=len(linked & absent),
            unlinked_only=len(absent - linked),
            without_link_and_without_linked_source=sum(
                r["article_doi"] not in linked for r in alerts
            ),
        ),
        date_fields=dict(
            all=dict(Counter(r["field_relative_to_story"] for r in alerts)),
            unlinked=dict(Counter(r["field_relative_to_story"] for r in hidden)),
        ),
    )
    if out:
        dump(out, "mentions_outlets.csv", byfile)
        dump(out, "mentions_alerts.csv", alerts)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--tab", type=Path)
    parser.add_argument(
        "--initialize",
        action="store_true",
        help="Save a new local expectation only when none exists",
    )
    args = parser.parse_args()
    if args.tab and not args.source:
        parser.error("Supply the original file with --source to compare TAB")
    if args.source:
        require(
            project(args.source, args.tab) == (BASE / "coded.csv").read_bytes(),
            "Different source projection",
        )
    values = compute(args.out)
    if args.initialize:
        with EXPECTED.open("x", encoding="utf-8") as f:
            f.write(json.dumps(values, sort_keys=True, indent=2) + "\n")
    require(read(EXPECTED) == values, "Published results differ")
    print(json.dumps(values, sort_keys=True))
