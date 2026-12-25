"""Replay title and index comparisons after the frozen six-journal check."""

import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path

from pathways_input import CONTROL, GROUPS, OUT, origins, relations, title_ids
from repeat_check import evidence as frozen_ids
from verify_v4 import EX, read, require, table, write

from noticetrace.evaluate import checked_routes
from noticetrace.genres import ledger
from noticetrace.jats import extract_directory
from noticetrace.title_observations import check_titles

EXPECTED = Path(__file__).with_name("pathways_totals.json")
FILE = OUT / "target_titles.csv"


def title_rows():
    rows = read(OUT / "titles.json")["records"]
    return [
        dict(article_doi=a, title=v["title"].strip())
        for a, v in sorted(rows.items())
        if v["title"].strip()
    ]


def verify():
    data = read(OUT / "follow.json")
    prior = read(EX / "identifiers/follow.json")
    people, links = checked_routes(data)
    require(
        sorted(people) == origins() == (OUT / "origins.txt").read_text().splitlines()
        and data["meta"]["query"] == CONTROL,
        "Supplementary query drift",
    )
    titles = read(OUT / "titles.json")
    require(
        titles["keys"] == title_ids()
        and set(titles["records"]) <= set(titles["keys"])
        and table(FILE) == title_rows(),
        "Target titles changed",
    )
    for a, r in titles["records"].items():
        from urllib.parse import unquote

        req = titles["requests"][r["request"] - 1]
        require(
            req["status"] == 200
            and (
                "doi:" + a in unquote(req["url"])
                or req["url"] == "https://api.crossref.org/works/" + a
            ),
            "Wrong title receipt",
        )
    allrows = []
    stats = {}
    conflicts = []
    for s in GROUPS:
        folder = EX / s / "xml"
        log, _ = extract_directory(folder)
        texts = ledger(folder, log)
        snapshot = prior if s != "repeated" else data
        ids = relations(s, snapshot)
        old = frozen_ids(folder, log, snapshot)
        require(
            len(old) == len(ids)
            and all(
                x == y
                or (
                    x["scheme"] == "pubmed"
                    and x["identifier_state"] == "embedded_only"
                    and y["identifier_state"] == "same_pmid"
                    and x["href_doi"] == y["href_doi"] == ""
                )
                for x, y in zip(old, ids)
            ),
            "Unplanned alias effect",
        )
        cases = check_titles(texts, ids, FILE)
        for r in cases:
            body = next(m for m in ids if m["file"] == r["file"] and m["position"] == r["position"])
            timing = next(v["title"] for v in texts if v["file"] == r["file"])
            detail = dict(
                frame=s,
                document_title=timing,
                **r,
                identifier_state=body["identifier_state"],
                link_routes=body["link_routes"],
                object_routes=body["object_routes"],
            )
            allrows.append(detail)
        for m in ids:
            if m["identifier_state"] == "different_doi":
                rows = [
                    y for y in cases if y["file"] == m["file"] and y["position"] == m["position"]
                ]
                conflicts.append(
                    dict(
                        id=m["file"][:-4],
                        doi=m["document_doi"],
                        link=m["href_doi"],
                        embedded=m["object_dois"],
                        link_routes=m["link_routes"],
                        object_routes=m["object_routes"],
                        link_title=next(x["title_state"] for x in rows if "href_doi" in x["roles"]),
                        object_title=next(
                            x["title_state"] for x in rows if "object_dois" in x["roles"]
                        ),
                    )
                )
        stats[s] = dict(
            documents=len(log),
            relations=len(ids),
            scheme_changes=sum(x != y for x, y in zip(old, ids)),
            states=dict(Counter(x["identifier_state"] for x in ids)),
            by_scheme=dict(Counter(x["scheme"] for x in ids)),
            title_states=dict(Counter(x["title_state"] for x in cases)),
        )
    result = dict(
        queries=len(titles["keys"]),
        titles=len(title_rows()),
        new_targets=len(people),
        links=len(links),
        documents=sum(d["documents"] for d in stats.values()),
        relations=sum(d["relations"] for d in stats.values()),
        cases=len(allrows),
        summary=stats,
        conflicts=conflicts,
        title_states=dict(Counter(x["title_state"] for x in allrows)),
        digests={
            p.name: sha256(p.read_bytes()).hexdigest()
            for p in (FILE, OUT / "origins.txt", OUT / "follow.json", OUT / "titles.json")
        },
    )
    return result, allrows


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rows", type=Path)
    args = p.parse_args()
    result, rows = verify()
    require(read(EXPECTED) == result, "Changed pathway observations")
    if args.rows:
        write(args.rows / "pathways.csv", rows)
    print("DOIs requested", result["queries"], "title comparisons", result["title_states"])
