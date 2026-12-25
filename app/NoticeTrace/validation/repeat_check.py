"""Recreate the six-journal multi-notice enrichment offline."""

import argparse
import importlib.util
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

from repeat_collect import JOURNALS, frame
from verify_v4 import EX, assessment, read, require, table, write

from noticetrace.collect import doi
from noticetrace.jats import extract_directory


def original_comparator():
    path = Path(__file__).with_name("before_alias.py")
    if (
        sha256(path.read_bytes()).hexdigest()
        != "2c7c0aedadac6e758bdb39c17cbecbe553d77ccb5603a2509f5f8a11d47aa29e"
    ):
        raise ValueError("Archived comparison has changed")
    spec = importlib.util.spec_from_file_location("noticetrace.before_alias", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.evidence


evidence = original_comparator()

BASE = EX / "repeated"
EXPECTED = Path(__file__).with_name("repeat_totals.json")


def overlaps():
    groups = defaultdict(set)
    for file in [
        *sorted(EX.glob("*/follow.json")),
        EX / "frontiers/title_follow.json",
        *[
            EX / p
            for p in [
                "follow.json",
                "calendar2024.json",
                "may2024.json",
                "candidates.json",
                "external.json",
                "communication/pairs.json",
            ]
        ],
    ]:
        if file.parent.name not in {"visibility", "repeated", "pathways", "captions", "digest"}:
            groups[str(file.relative_to(EX).as_posix())].update(read(file)["crossref"])
    for group in ("frontiers", "replication", "challenge"):
        groups[group].update(d["notice"] for d in read(EX / group / "ledger.json"))
    groups["titles"].update(d["doi"].lower() for d in table(EX / "titles/catalogue.csv"))
    for r in table(EX / "visibility/reference.csv"):
        groups["published_sample"].update((r["notice_doi"], r["article_doi"]))
    return groups


def verify():
    inputs = {k: read(BASE / (k + ".json")) for k in JOURNALS}
    sample = frame(inputs)
    require(sample == read(BASE / "selection.json"), "Selection drift")
    papers = read(BASE / "pmids.json")
    targets = {r["pmid"]: doi(r["doi"]) for r in papers["records"]}
    require(
        set(targets) == set(sample["selected"])
        and len(papers["records"]) == len(targets) == papers["requests"][-1]["hit_count"]
        and all(targets.values()),
        "MED lookup incomplete",
    )
    ledger = read(BASE / "ledger.json")
    require(
        len(ledger) == len(sample["documents"])
        and all(
            all(r[k] == v for k, v in item.items()) for item, r in zip(sample["documents"], ledger)
        ),
        "Selected list changed",
    )
    rows = assessment("repeated")
    xml = BASE / "xml"
    log, pairs = extract_directory(xml)
    rel = evidence(xml, log)
    expected = {(a["notice_doi"], a["article_doi"]) for a in pairs}
    require(
        {(r["document_doi"], r["href_doi"]) for r in rel if r["href_doi"]} == expected,
        "New ID differs",
    )
    groups = overlaps()

    def earlier(ids):
        return "|".join(sorted(k for k, t in groups.items() if t & ids))

    group_matches = defaultdict(list)
    typed, visible = {}, {}
    for r, x in zip(rows, ledger):
        pmids = set(x["group_ids"])
        orig = {targets[k] for k in pmids}
        n = x["notice"]
        require(r["doi"] == n, "Order changed")
        refs = [v for v in rel if v["document_doi"] == n]
        named = {o for v in refs for o in v["object_dois"].split(" | ") if o}
        a = set(r["typed_targets"].split("|")) - {""}
        b = set(r["html_button"].split("|")) - {""}
        typed[n] = earlier({n})
        visible[n] = earlier(orig)
        for t in pmids:
            group_matches[t].append((targets[t] in a, targets[t] in b))
        r.update(
            pmids="|".join(sorted(pmids)),
            med_articles="|".join(sorted(orig)),
            embedded="|".join(sorted(named)),
            med_equals_typed=int(orig == a),
            med_equals_button=int(orig == b),
            med_equals_object=int(orig == named),
            overlap_document=typed[n],
            overlap_article=visible[n],
            id_check="|".join(v["identifier_state"] for v in refs),
            xml_status=x["xml"]["status"],
            html_status=x["html"]["status"],
        )

    def counts(field):
        return dict(Counter(str(row[field]) for row in rows))

    total = dict(
        records=sample["records"],
        missing=sample["other"],
        duplicates=sample["duplicate"],
        pmids=sample["unique_pmids"],
        eligible=len(sample["eligible"]),
        chosen=len(sample["selected"]),
        distinct_dois=len(set(targets.values())),
        notices=len(rows),
        journals={
            k: dict(
                records=len(f["records"]),
                documents=sum(r["journal"] == JOURNALS[k][1] for r in rows),
            )
            for k, f in inputs.items()
        },
        counts={
            k: counts(k)
            for k in (
                "comparison",
                "html_type",
                "xml_type",
                "flag",
                "target_state",
                "xml_status",
                "html_status",
                "med_equals_typed",
                "med_equals_button",
                "med_equals_object",
            )
        },
        both_links=sum(all(y[0] for y in x) for x in group_matches.values()),
        both_buttons=sum(all(y[1] for y in x) for x in group_matches.values()),
        overlap_documents=sum(bool(v) for v in typed.values()),
        overlap_articles=sum(bool(earlier({v})) for v in set(targets.values())),
        overlap_groups={
            k: dict(documents=len(set(typed) & g), articles=len(set(targets.values()) & g))
            for k, g in sorted(groups.items())
            if set(typed) & g or set(targets.values()) & g
        },
        links=len(pairs),
        via=sum(bool(r["via_notice"]) for r in rows),
        relations=len(rel),
        id_states=dict(Counter(r["identifier_state"] for r in rel)),
        both_fields=sum(bool(r["href_doi"] and r["object_dois"]) for r in rel),
        different=sum(r["identifier_state"] == "different_doi" for r in rel),
    )
    total["digests"] = {
        str(p.relative_to(EX).as_posix()): sha256(p.read_bytes()).hexdigest()
        for p in sorted(BASE.rglob("*")) + [EX / "technical/repeated.json"]
        if p.suffix in (".json", ".xml", ".csv")
    }
    return total, rows


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rows", type=Path)
    args = p.parse_args()
    result, rows = verify()
    require(read(EXPECTED) == result, "Changed six-title study")
    if args.rows:
        write(args.rows / "repeated.csv", rows)
    print(
        "Grouped papers",
        result["chosen"],
        "ID checks",
        result["id_states"],
        "buttons",
        result["counts"]["target_state"],
    )
