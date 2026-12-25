"""Separate reading of raw relation fields and PubMed observations, then comparison to the distributed software.
No live services are needed. Run with --out NEW_DIRECTORY to export the evidence rows.
"""

import argparse
import csv
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

from status_frame import EX, GROUPS, frame, load

from noticetrace.audit import audit
from noticetrace.flags import inspect

HERE = Path(__file__).resolve().parent
PRIMARY = EX / "status"
EXT = EX / "status_frame"
CORR = {"correction", "corrigendum", "erratum"}
STATUS = {"withdrawal", "retraction", "partial_retraction", "expression_of_concern"}
MED = {
    "Retraction of",
    "Retraction in",
    "Partial retraction of",
    "Partial retraction in",
    "Expression of concern in",
    "Expression of concern for",
}
ERR = {"Erratum for", "Erratum in"}
NAMES = ["article_doi", "notice_doi", "article_pmid", "notice_pmid"]
XML = {
    "retraction": ("RetractionOf", "RetractionIn", "Retraction Notice"),
    "concern": ("ExpressionOfConcernFor", "ExpressionOfConcernIn", "Expression of Concern"),
    "erratum": ("ErratumFor", "ErratumIn", "Published Erratum"),
}


def guard(ok, why):
    if not ok:
        raise ValueError(why)


def join(a):
    return " | ".join(sorted(a))


def raw_state(s, r):
    # Inputs in both frames are bare DOIs. Require exact counterpart and direction.
    a, n, p, q = [r[k] for k in NAMES]

    def cr(i, j, field):
        block = s["crossref"].get(i, {})
        if block.get("status") != 200 or str(block.get("DOI", "")).lower().strip() != i:
            return set()
        return {
            str(t.get("type", "")).lower().strip()
            for t in block.get(field, [])
            if str(t.get("DOI", "")).lower().strip() == j
        }

    def med(i, j):
        if not i or not j or i == j:
            return set()
        return {
            t["type"]
            for t in s["med"][i]["relations"]
            if str(t.get("id", "")) == j and t.get("source") == "MED"
        }

    f, b = cr(a, n, "updated-by"), cr(n, a, "update-to")
    m, k = med(p, q), med(q, p)
    cf = f | b
    events = ({"Retraction in", "Partial retraction in", "Expression of concern in"} & m) | (
        {"Retraction of", "Partial retraction of", "Expression of concern for"} & k
    )
    normal = "Erratum in" in m or "Erratum for" in k
    conflict = bool((cf & CORR and events) or (cf & STATUS and normal))
    return dict(
        cr_forward=join(f),
        cr_reverse=join(b),
        med_forward=join(m),
        med_reverse=join(k),
        cr_from_article=int(bool(f & CORR)),
        cr_correction=int(bool(cf & CORR)),
        cr_status=int(bool(cf & STATUS)),
        cr_missing=int("unavailable" in (r["cr_article"], r["cr_notice"])),
        med_correction=int(normal),
        med_status=int(bool(events)),
        signal=int(conflict),
    )


def inspected(s):
    views = inspect(s, audit(s)[0])[1]
    result = {}
    for r in views:
        state = raw_state(s, r)
        marks = set(r["_flags"].split())
        guard(
            bool(state["signal"]) == ("cross_index_status" in marks),
            "Reconstruction disagrees with warning",
        )
        guard(
            bool(state["cr_from_article"]) == (r["cr_article"] == "match"),
            "Different candidate count",
        )
        key = r["article_doi"], r["notice_doi"]
        guard(key not in result, "Duplicate pair")
        result[key] = dict(
            report_row=len(result) + 1,
            **{k: r[k] for k in NAMES},
            **state,
            article_warning=int("article_status" in marks),
            mixed_crossref=int("mixed_labels" in marks),
            old_warning=int(bool(marks - {"cross_index_status"})),
        )
    return result


def pub(row, records, group):
    p = row["article_pmid"]
    q = row["notice_pmid"]
    source = records.get(p, {})
    notice = records.get(q, {})
    back, fwd, typ = XML[group]
    types = notice.get("types", [])
    return dict(
        pubmed_present=int(bool(source and notice)),
        pubmed_doi=int(
            row["notice_doi"] in notice.get("doi", [])
            and row["article_doi"] in source.get("doi", [])
        ),
        pubmed_target=int([back, p] in notice.get("relations", [])),
        pubmed_inverse=int([fwd, q] in source.get("relations", [])),
        pubmed_type=int(
            typ in types or group == "retraction" and "Retraction of Publication" in types
        ),
        pubmed_types=join(types),
    )


def total(rows, key):
    return sum(r[key] for r in rows)


def describe(rows):
    return dict(
        n=len(rows),
        articles=len({r["article_doi"] for r in rows}),
        marked_articles=len({r["article_doi"] for r in rows if r["signal"]}),
        both_cr_types=sum(bool(r["cr_correction"] and r["cr_status"]) for r in rows),
        **{
            k: total(rows, k)
            for k in [
                "cr_from_article",
                "cr_correction",
                "cr_status",
                "cr_missing",
                "med_correction",
                "med_status",
                "signal",
                "article_warning",
                "mixed_crossref",
                "old_warning",
            ]
        },
    )


def pubtotals(rows):
    return {
        k: total(rows, k)
        for k in ["pubmed_present", "pubmed_doi", "pubmed_target", "pubmed_inverse", "pubmed_type"]
    }


def external():
    s = load(EX / "visibility/follow.json")
    types = load(PRIMARY / "med_types.json")
    ncbi = load(PRIMARY / "pubmed.json")["records"]
    titles = load(PRIMARY / "cr_title_prefix.json")
    pairs = inspected(s)
    rows = list(pairs.values())
    guard(
        set(types) == {r["notice_pmid"] for r in rows if r["notice_pmid"]},
        "MED type projection mismatch",
    )
    dkeys = {r["notice_doi"] for r in rows if r["cr_from_article"]}
    guard(dkeys == set(titles["values"]) | set(titles["missing"]), "Title coverage")
    for r in rows:
        q = r["notice_pmid"]
        r["med_publication_types"] = join(types.get(q, {}).get("types", []))
        r["cr_title"] = (
            titles["values"]
            .get(r["notice_doi"], {})
            .get("prefix", "missing" if r["cr_from_article"] else "outside")
        )
        r["returned_other_doi"] = titles["mismatched"].get(r["notice_doi"], {}).get("returned", "")
        r["title_cue"] = int(
            r["cr_title"] not in {"missing", "outside", "other", "no_title", "several_titles"}
        )
        info = dict(
            pubmed_present="",
            pubmed_doi="",
            pubmed_target="",
            pubmed_inverse="",
            pubmed_type="",
            pubmed_types="",
        )
        if r["signal"]:
            rel = r["med_reverse"]
            kind = next(g for g, (_, k) in GROUPS.items() if k == rel)
            info = pub(r, ncbi, kind)
        r.update(info)
    cr = [r for r in rows if r["cr_from_article"]]
    selected = [r for r in rows if r["signal"]]
    guard(
        set(ncbi) == {r[k] for r in selected for k in ("article_pmid", "notice_pmid")},
        "PubMed coverage",
    )
    cues = [r for r in cr if r["title_cue"]]
    t = dict(
        frame=describe(rows),
        crossref_candidates=describe(cr),
        pubmed=pubtotals(selected),
        same_type_list=sum(r["pubmed_types"] == r["med_publication_types"] for r in selected),
        crossref_titles=dict(Counter(r["cr_title"] for r in cr)),
        title_cues=describe(cues),
        mismatched_title_doi=len(titles["mismatched"]),
        cooccurrence=dict(
            matched_prefix_and_pair=sum(r["signal"] for r in cues),
            prefix_alone=sum(not r["signal"] for r in cues),
            pair_alone=sum(r["signal"] and not r["title_cue"] for r in cr),
            neither=sum(not r["signal"] and not r["title_cue"] for r in cr),
            flagged_also_article=total(selected, "article_warning"),
            flagged_also_mixed=total(selected, "mixed_crossref"),
        ),
        cue_with_neither=sum(not r["old_warning"] and not r["signal"] for r in cues),
        by_med_label={
            k: dict(
                describe([r for r in selected if r["med_reverse"] == label]),
                **pubtotals([r for r in selected if r["med_reverse"] == label]),
            )
            for k, (_, label) in GROUPS.items()
        },
    )
    return t, rows


def extension():
    selected, counts = frame(EXT)
    s = load(EXT / "known.json")
    xml = load(EXT / "pubmed.json")
    titles = load(EXT / "title_prefix.json")
    guard(
        {r["notice_doi"] for r in selected} == set(titles["values"]) | set(titles["missing"]),
        "Wrong title query universe",
    )
    pairs = inspected(s)
    guard(len(selected) == len(pairs) == len(s["pairs"]), "Changed pair selection")
    rows = []
    frequency = Counter(r["article_doi"] for r in selected)
    for q in selected:
        r = pairs[q["article_doi"], q["notice_doi"]]
        r["same_paper_count"] = frequency[q["article_doi"]]
        guard(all(r[k] == q[k] for k in NAMES), "PMID/DOI identity unresolved")
        a, n = q["article_doi"], q["notice_doi"]
        r["notice_prefix"] = n.split("/")[0]
        r["journal"] = s["med"][q["notice_pmid"]].get("journal", "")
        r["cr_title"] = titles["values"].get(n, {}).get("prefix", "missing")
        r["title_cue"] = int(
            r["cr_title"] not in {"other", "no_title", "several_titles", "missing"}
        )
        for src, tar, field, d in [(a, n, "updated-by", "article"), (n, a, "update-to", "notice")]:
            packet = s["crossref"][src]
            relation = (
                [
                    (v["type"].strip().lower(), v.get("source", ""))
                    for v in packet.get(field, [])
                    if v.get("DOI", "").strip().lower() == tar
                ]
                if packet.get("status") == 200 and packet.get("DOI", "").strip().lower() == src
                else []
            )
            r[d + "_http"] = packet.get("status", "")
            r[d + "_sources"] = join([k + " (" + v + ")" for k, v in relation])
            r[d + "_correction_entries"] = sum(k in CORR for k, v in relation)
        rows.append(dict(**r, group=q["group"], **pub(q, xml["records"], q["group"])))

    def summarize(values):
        marked = [v for v in values if v["signal"]]
        special = sorted({v["notice_prefix"] for v in marked})
        return dict(
            **describe(values),
            marked_prefixes={
                p: dict(
                    total=sum(v["notice_prefix"] == p for v in values),
                    marked=sum(v["notice_prefix"] == p for v in marked),
                )
                for p in special
            },
            marked_journals=dict(Counter(v["journal"] for v in marked)),
            marked_notice_sources=dict(Counter(v["notice_sources"] for v in marked)),
            marked_duplicated=sum(v["article_correction_entries"] > 1 for v in marked),
            titles=dict(Counter(v["cr_title"] for v in values)),
            title_cue=total(values, "title_cue"),
            flags_title=total(marked, "title_cue"),
            **pubtotals(values),
            cr_no_eligible_label=sum(not r["cr_status"] and not r["cr_correction"] for r in values),
        )

    return dict(
        selection=counts,
        by_group={g: summarize([r for r in rows if r["group"] == g]) for g in GROUPS},
        all=summarize(rows),
        absent_xml=len(xml["missing"]),
        repeated_papers=sum(v > 1 for v in frequency.values()),
        n_pmids=len(xml["records"]),
        only_status=sum(r["cr_status"] and not r["cr_correction"] for r in rows),
        only_correction=sum(r["cr_correction"] and not r["cr_status"] for r in rows),
        no_cr_type_available=sum(
            not r["cr_status"] and not r["cr_correction"] and not r["cr_missing"] for r in rows
        ),
        matched_also_article=sum(r["signal"] and r["article_warning"] for r in rows),
        matched_also_mixed=sum(r["signal"] and r["mixed_crossref"] for r in rows),
    ), rows


def run():
    ext, x = external()
    added, a = extension()
    for line in [
        line
        for lock in ["status-extension-lock.txt", "status-followup-lock.txt"]
        for line in (EX.parent / "docs" / lock).read_text(encoding="utf8").splitlines()[1:]
    ]:
        expected, path = line.split()
        guard(
            sha256((EX.parent / path).read_bytes()).hexdigest() == expected,
            "Extension files changed",
        )
    hashes = {
        str(p.relative_to(EX)): sha256(p.read_bytes()).hexdigest()
        for root in [PRIMARY, EXT]
        for p in sorted(root.glob("*.json"))
    }
    return dict(external=ext, extension=added, inputs=hashes), {
        "status_visibility": x,
        "status_extension": a,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    stats, data = run()
    guard(stats == load(HERE / "status_totals.json"), "Unexpected status totals")
    if a.out:
        a.out.mkdir(exist_ok=False, parents=True)
        for name, rows in data.items():
            with (a.out / (name + ".csv")).open("x", encoding="utf-8-sig", newline="") as f:
                w = csv.DictWriter(f, fieldnames=rows[0].keys())
                w.writeheader()
                w.writerows(rows)
    print(json.dumps(stats, sort_keys=True))


if __name__ == "__main__":
    main()
