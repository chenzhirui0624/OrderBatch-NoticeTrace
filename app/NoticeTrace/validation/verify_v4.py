"""Recompute the separate publisher, genre and passage comparisons offline."""

import csv
import hashlib
import json
import sys
from collections import Counter
from datetime import date
from pathlib import Path
from xml.dom.minidom import parseString

from button_inputs import get_rows
from frontiers_collect import cues
from genre_collect import CHALLENGE, JOURNALS, selection
from order_check import verify_order
from stress import stress, verify_scale
from title_catalogue import entries
from title_sensitivity import check_titles

from noticetrace.genres import examine
from noticetrace.genres import ledger as genre_rows
from noticetrace.jats import extract_directory
from noticetrace.leads import screen
from noticetrace.targets import compare_targets
from noticetrace.trace import compare_values

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"
F = EX / "frontiers"
R = EX / "replication"
C = EX / "challenge"
D = EX / "technical"
N = EX / "news"


def require(cond, msg):
    if not cond:
        raise ValueError(msg)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def table(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(dest, rows):
    with dest.open("x", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def dom():
    old = read(EX / "publisher_anchors.json")
    new = read(D / "publisher.json")["rows"]
    first = read(D / "publisher_request.json")["rows"]
    require(len(old) == len(new) == len(first), "Publisher ledger length changed")
    newkeys = set()
    allkeys = set()
    out = []
    diff = []
    documents = set()
    for row, raw, r in zip(old, first, new):
        key = "_".join([row["id"], row["side"], row["route"]])
        direction = (row["id"], row["side"])
        require(
            raw["sha256"] == row["sha256"] == r["sha256"] and raw["key"] == r["key"] == key,
            "DOM capture mismatch",
        )
        allkeys.add(direction)
        hits = row.get("hits", [])
        if "hits" in row:
            documents.add(direction)
        require(("hits" in row) == (r["state"] == "parsed"), "Mismatched input inclusion")
        require(
            len(hits) == r.get("hit_count", 0)
            and sorted({a["href"] for a in hits}) == r.get("exact", []),
            "DOM target differs",
        )
        if hits:
            newkeys.add(direction)
        if r.get("hit_count") != raw.get("hit_count"):
            diff.append(key)
        out.append(
            dict(
                id=key,
                http=row["status"],
                eligible=int("hits" in row),
                state=r["state"],
                python_links=len(hits) if "hits" in row else "",
                browser_request=raw.get("hit_count", ""),
                browser_final=r.get("hit_count", ""),
                sha256=r["sha256"],
            )
        )
    direct = {
        (r["id"], k)
        for r in table(EX / "publisher_review.csv")
        for k in ["a", "n"]
        if r[k + "_code"] == "direct"
    }
    require(direct == newkeys, "Coding disagrees with retrieved hrefs")
    return dict(
        requests=len(out),
        directions=len(allkeys),
        assessable_directions=len(documents),
        direct=len(newkeys),
        states=dict(Counter(row["state"] for row in out)),
        request_count=sum(x.get("hit_count", 0) for x in first),
        final_count=sum(x.get("hit_count", 0) for x in new),
        affected=diff,
    ), out


def news():
    record = read(N / "observation.json")
    b = read(D / "news.json")["rows"][0]
    require(
        record["request"]["sha256"] == b["sha256"]
        and b["update"][:10] == record["displayed_update"],
        "Story mismatch",
    )
    require(
        [
            b[k]
            for k in (
                "editor_note",
                "original",
                "first_notice",
                "second_notice",
                "ref_comparison",
                "estimate",
                "revised_estimate",
            )
        ]
        == [1, 1, 2, 0, 1, 1, 0],
        "Unexpected story evidence",
    )
    result = {}
    for name, base, src in [("news", "", N), ("climate", "climate_", EX / "editorial")]:
        snap = read(src / "follow.json")
        rm = compare_values(
            snap, N / (base + "items.csv"), N / (base + "events.csv"), N / (base + "values.csv")
        )
        result[name] = [
            [
                r[k]
                for k in ["item_id", "notice_doi", "match", "timing", "edition_minus_notice_days"]
            ]
            for r in rm
        ]
        if name == "news":
            require(
                set(map(tuple, snap["pairs"]))
                == {(record["article"], n["doi"]) for n in record["notices"]},
                "Notices not recovered",
            )
            for obs, v in zip(record["notices"], ["420000", "34700"]):
                (r,) = [
                    r
                    for r in rm
                    if r["notice_doi"] == obs["doi"] and r["quantity"] == obs["quantity"]
                ]
                diff = (
                    date.fromisoformat(b["update"][:10])
                    - date.fromisoformat(obs["med_first_publication"])
                ).days
                require(
                    r["route"] == "Crossref+MED"
                    and r["med_date"] == obs["med_first_publication"]
                    and int(r["edition_minus_notice_days"]) == diff
                    and r["value"] == v
                    and all(r[k] == obs[k] for k in ("before", "after", "unit")),
                    "Notice values differ",
                )
        else:
            for version in read(ROOT / "validation/versions.json")["versions"]:
                require(
                    [r["value"] + r["unit"] for r in rm] == version["percentages"]
                    and all(r["match"] == "stable" for r in rm),
                    "Abstract disagreement",
                )
    items = compare_values(
        read(N / "follow.json"), N / "context_items.csv", N / "events.csv", N / "values.csv"
    )
    result["context"] = [
        [r["item_id"], r["match"], r["companion_count"]]
        for r in items
        if r["match"] in ("prior", "revised")
    ]
    require(
        len(items) == 14
        and result["context"]
        == [
            ["L01", "revised", "1"],
            ["L02", "prior", "0"],
            ["L03", "prior", "1"],
            ["T01", "prior", "1"],
            ["T02", "revised", "1"],
            ["T03", "prior", "1"],
            ["T04", "revised", "1"],
        ],
        "Context comparison drift",
    )
    return result


def xml_check(raw):
    # Read explicit typed targets through minidom. No production XML parser is used here.
    require(b"<!ENTITY" not in raw.upper(), "Entity declaration")
    doc = parseString(raw)
    root = doc.documentElement
    meta = root.getElementsByTagName("article-meta")[0]
    ids = [
        node.firstChild.data.strip().lower()
        for node in meta.getElementsByTagName("article-id")
        if node.getAttribute("pub-id-type") == "doi"
    ]
    require(len(ids) == 1, "Bad item ID")
    tags = meta.getElementsByTagName("related-article")
    targets = set()
    if root.getAttribute("article-type") == "correction":
        for item in tags:
            v = item.getAttributeNS("http://www.w3.org/1999/xlink", "href").strip().lower()
            for prefix in (
                "https://doi.org/",
                "http://doi.org/",
                "http://dx.doi.org/",
                "https://dx.doi.org/",
            ):
                if v.startswith(prefix):
                    v = v[len(prefix) :]
            if (
                item.getAttribute("related-article-type") == "corrected-article"
                and v.startswith("10.")
                and "/" in v
                and v != ids[0]
            ):
                targets.add(v)
    return ids[0], targets


def assessment(pos):
    base = EX / pos
    docs = read(base / "ledger.json")
    parsed = read(D / (pos + ".json"))["rows"]
    require(len(docs) == len(parsed), "Ledger missing records")
    require(table(base / "buttons.csv") == list(get_rows(pos)), "Supplementary buttons differ")
    log, pairs = extract_directory(base / "xml")
    side = {
        r["file"]: r
        for r in compare_targets(genre_rows(base / "xml", log), pairs, base / "buttons.csv")
    }
    rows = []
    for row, web in zip(docs, parsed):
        key = row["id"]
        n = row["notice"]
        require(
            key == web["key"] and row["html"]["sha256"] == web["sha256"], "Page identity differs"
        )
        p = base / "xml" / (key + ".xml")
        observed = web.get("headers", [])
        genre = observed[0] if len(observed) == 1 else ""
        eligible = web.get("identity") == [n] and genre and p.exists()
        label = ""
        flag = ""
        targets = set()
        relations = ""
        if p.exists():
            raw = p.read_bytes()
            own, targets = xml_check(raw)
            require(own == n, "XML has another DOI")
            report = examine(raw)
            label = report["document_type"]
            flag = report["flag"]
            relations = report["relation_types"]
            require(len(targets) == int(report["typed_pairs"]), "XML link counts differ")
        signal = flag in {"other_genre", "label_without_typed_pair", "incomplete_pair"}
        d = genre in {"correction", "corrigendum", "erratum"}
        mismatch = bool(targets) != d
        category = (
            ("TP" if signal and mismatch else "FP" if signal else "FN" if mismatch else "TN")
            if eligible and flag != "no_label"
            else "unassessed"
        )
        data = side.get(p.name, {})
        b = set(web.get("original_link", [])) if web.get("identity") == [n] else set()
        state = (
            "unobserved"
            if not b
            else "observed_only"
            if not targets
            else "same"
            if targets == b
            else "partial"
            if b & targets
            else "disjoint"
        )
        if data:
            require(state == data["target_state"], "Nonmatching target state")
        via = data.get("via_notice", "")
        rows.append(
            dict(
                id=key,
                journal=row.get("journal", "communication"),
                doi=n,
                selection=row.get("selection", "+".join(row.get("cues", []))),
                xml_type=label,
                relations=relations,
                typed_targets="|".join(sorted(targets)),
                html_type=genre,
                html_button="|".join(web.get("original_link", [])),
                flag=flag,
                comparison=category,
                target_state=data.get("target_state", "unassessed"),
                via_notice=via,
                page_resolvers="|".join(web.get("other_resolvers", [])),
                xml_url=row["xml"]["url"],
                page_url=row["html"]["url"],
            )
        )
    return rows


def frontiers():
    frame = read(F / "records.json")
    ledger = read(F / "ledger.json")
    require(list(entries(frame)) == table(F / "catalogue.csv"), "Frontiers catalogue drift")
    require(cues(F) == {r["notice"]: r["cues"] for r in ledger}, "Selection mismatch")
    edges = {(r["article_doi"], r["notice_doi"]) for r in table(F / "reference.csv")}
    rows = assessment("frontiers")
    require(
        edges == {(a, r["doi"]) for r in rows for a in r["typed_targets"].split("|") if a},
        "XML extraction mismatch",
    )
    found = read(F / "follow.json")
    extra = read(F / "title_follow.json")
    leads, stats = screen(F / "catalogue.csv")
    titles = {(r["possible_article_doi"], r["notice_doi"]) for r in leads if r["status"] == "lead"}
    queries = {s["article_doi"] for s in found["seeds"]}
    require(
        queries == {a for a, n in edges} == set((F / "origins.txt").read_text().splitlines()),
        "Incomplete query list",
    )
    require(
        {a for a, n in titles} - queries == {s["article_doi"] for s in extra["seeds"]},
        "Unverified title exception",
    )
    cr = {(s["article_doi"], s["notice_doi"]) for s in found["discovery"] if "Crossref" in s["via"]}
    med = {(s["article_doi"], s["notice_doi"]) for s in found["discovery"] if "MED" in s["via"]}
    button = {(a, r["doi"]) for r in rows for a in r["html_button"].split("|") if a}
    labelled = {
        (a, r["doi"])
        for r in rows
        for a in r["html_button"].split("|")
        if a and r["html_type"] in {"correction", "erratum", "corrigendum"}
    }
    require(len({r["doi"] for r in rows}) == len(rows), "Repeated document")
    require(all(r["comparison"] != "unassessed" for r in rows), "Inaccessible HTML or XML")
    for row in rows:
        n = row["doi"]
        row.update(
            title_leads="|".join(sorted(a for a, j in titles if j == n)),
            crossref="|".join(sorted(a for a, j in cr if j == n)),
        )

    def stats_subset(omit=""):
        x, y, c, b, h, m = [
            {(a, n) for a, n in group if n != omit}
            for group in [edges, titles, cr, button, labelled, med]
        ]
        return dict(
            xml_pairs=len(x),
            xml_documents=len({n for a, n in x}),
            papers=len({a for a, n in x}),
            title_proposals=len(y),
            index_intersection=len(x & (c | m)),
            index_extra=len((c | m) - x),
            title_intersection=len(x & y),
            title_only=len(y - x),
            xml_only_vs_title=len(x - y),
            med=len(m & x),
            cr=len(c & x),
            html_link=len(b),
            html_and_xml=len(x & b),
            html_displayed_pairs=len(h),
            html_displayed_and_xml=len(h & x),
            html_displayed_and_titles=len(h & y),
        )

    return dict(
        records=stats["records"],
        documents=len(rows),
        headings=dict(Counter(r["html_type"] for r in rows)),
        signal_vs_discrepancy=dict(Counter(r["comparison"] for r in rows)),
        all=stats_subset(),
        no_pilot=stats_subset("10.3389/fcomm.2023.1280881"),
        extra_lookup=len(extra["pairs"]),
        retry_count=len(read(F / "retry.json")),
    ), rows


def replication(which="replication"):
    group_list = JOURNALS if which == "replication" else CHALLENGE
    frames = [read(EX / which / (j + ".json")) for j in group_list]
    expected = []
    sources = {}
    for f in frames:
        keys, count = selection(f)
        j = f["journal"]
        years = set(range(2020, 2026)) if which == "replication" else {2021}
        require(
            f["issn"] == group_list[j][0]
            and len(f["records"]) == sum(m["n"] for m in f["requests"])
            and set(v["year"] for v in f["records"].values()) <= years,
            "Catalogue mismatch",
        )
        expected.extend((j, k, v) for k, v in keys)
        sources[j] = dict(frame=len(f["records"]), comparison_pool=count, selected=len(keys))
    rows = assessment(which)
    require([(x["journal"], x["doi"], x["selection"]) for x in rows] == expected, "Selection drift")
    earlier = read(F / "ledger.json")
    other = {r["notice"] for r in earlier}
    for p in [
        EX / "calendar2024.json",
        EX / "external.json",
        EX / "candidates.json",
        EX / "publisher/follow.json",
        EX / "cohort/follow.json",
        EX / "communication/pairs.json",
        EX / "titles/follow.json",
        EX / "calendar_discovery/follow.json",
        EX / "news/follow.json",
    ]:
        other.update(read(p)["crossref"])
    other.update(r["doi"].lower() for r in table(EX / "titles/catalogue.csv"))
    if which == "challenge":
        other.update(x["notice"] for x in read(R / "ledger.json"))
    for x in rows:
        x["overlap"] = int(x["doi"] in other)

    def group(records):
        return dict(
            n=len(records),
            buttons=dict(Counter(x["target_state"] for x in records if x["typed_targets"])),
            via=sum(bool(x["via_notice"]) for x in records),
            strata=dict(Counter(x["selection"] for x in records)),
            headings=dict(Counter(x["html_type"] for x in records)),
            confusion={
                k: sum(v["comparison"] == k for v in records)
                for k in ("TP", "FP", "FN", "TN", "unassessed")
            },
            flags=dict(Counter(x["flag"] for x in records)),
            typed=sum(bool(x["typed_targets"]) for x in records),
        )

    result = dict(
        source=sources,
        journals={j: group([x for x in rows if x["journal"] == j]) for j in group_list},
        strata={
            s: group([x for x in rows if x["selection"] == s])
            for s in sorted({x["selection"] for x in rows})
        },
        all=group(rows),
        unused=group([x for x in rows if not x["overlap"]]),
    )
    return result, rows


def verify(dest=None):
    result = dict(passages=news(), scaling=verify_scale())
    for name, func in [
        ("pages", dom),
        ("frontiers", frontiers),
        ("replication", replication),
        ("challenge", lambda: replication("challenge")),
        ("stress", stress),
        ("title_sensitivity", check_titles),
        ("order", verify_order),
    ]:
        result[name], rows = func()
        if dest:
            write(dest / (name + ".csv"), rows)
    result["digests"] = {
        str(p.relative_to(ROOT).as_posix()): hashlib.sha256(p.read_bytes()).hexdigest()
        for folder in (D, N, F, R, C)
        for p in sorted(folder.rglob("*"))
        if p.is_file() and p.suffix in (".json", ".xml", ".txt", ".csv")
    }
    return result


if __name__ == "__main__":
    dest = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if dest:
        dest.mkdir(parents=True, exist_ok=False)
    actual = verify(dest)
    require(actual == read(ROOT / "validation/expected_v4.json"), "Unexpected data or counts")
    print("Supplemental digests checked", len(actual["digests"]))
    for n in ("pages", "frontiers", "replication", "challenge", "stress"):
        print(n, actual[n].get("all", actual[n]))
