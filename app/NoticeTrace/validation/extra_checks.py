"""Verify archived observations and post hoc identifier diagnostics, offline."""

import csv
from collections import Counter
from hashlib import sha256
from pathlib import Path

import archive_inputs as web
import identifier_inputs as rel
from portability import verify as check_portability
from verify_v4 import EX, read, require, table

from noticetrace.evaluate import checked_routes
from noticetrace.history import analyse
from noticetrace.identifiers import evidence
from noticetrace.jats import extract_directory

EXPECTED = Path(__file__).with_name("extra_totals.json")


def archive():
    base = web.ARCHIVE
    dates = list(web.entries())
    require(
        read(base / "query.json")["sha256"]
        == sha256((base / "captures.json").read_bytes()).hexdigest(),
        "Different CDX index",
    )
    original = read(base / "captures.json")[1:]
    a = analyse(base / "manifest.csv", base / "probes.csv", observed=base / "counts.csv")
    copies = a["captures"]
    dom = read(EX / "technical/history.json")["rows"]
    receipts = table(base / "receipts.csv")
    require(
        len(original) == 20 and len(dom) == len(copies) == len(dates) == len(receipts) == 17,
        "Missing archive record",
    )
    observations = {(v["capture_id"], v["probe_id"]): int(v["count"]) for v in a["counts"]}
    sample = []
    for x, receipt, payload, source in zip(copies, receipts, dom, dates):
        ts, digest, url = source
        key = x["capture_id"]
        require(
            key == receipt["capture_id"] == payload["capture_id"]
            and x["page_url"] == payload["canonical"] == url
            and x["sha256"] == payload["sha256"] == receipt["html_sha256"],
            "Archive file mismatch",
        )
        require(
            receipt["cdx_digest"] == digest
            and receipt["raw_url"] == "https://web.archive.org/web/" + ts + "id_/" + url
            and ts == "".join(s for s in x["captured_utc"] if s.isdigit())
            and x["evidence_url"] == "https://web.archive.org/web/" + ts + "/" + url,
            "URL or time changed",
        )
        counts = {p["probe_id"]: observations[key, p["probe_id"]] for p in a["probes"]}
        require(payload["counts"] == counts, "Disagreement between parsers")
        sample.append(
            dict(
                id=key,
                utc=x["captured_utc"],
                shown=payload["displayed"],
                **counts,
                url=x["evidence_url"],
            )
        )
    changed = [r for r in a["transitions"] if r["transition"] != "unchanged"]
    require(
        {(r["earlier"], r["later"]) for r in changed} == {("H05", "H06")} and len(changed) == 5,
        "Change interval differs",
    )
    require(
        all(
            x["shown"][:10] == ("2024-10-17" if x["id"] <= "H05" else "2024-12-19") for x in sample
        ),
        "Displayed date changed",
    )
    return dict(
        indexed=len(original),
        digests=len(copies),
        comparisons=len(a["counts"]),
        intervals=len(copies) - 1,
        changed=changed,
    ), sample


def check_ids():
    data = read(rel.OUT / "follow.json")
    people, links = checked_routes(data)
    require(
        read(rel.OUT / "original_projections.json") == rel.previous(), "Initial projection drift"
    )
    require(
        data["meta"]["query"] == rel.CONTROL
        and sorted(people) == rel.seeds() == (rel.OUT / "origins.txt").read_text().splitlines(),
        "Different seed set",
    )
    rows = []
    fields = {}
    for pos in rel.GROUPS:
        folder = EX / pos / "xml"
        log, old = extract_directory(folder)
        ids = evidence(folder, log, data)
        strict = {(x["notice_doi"], x["article_doi"]) for x in old}
        require(
            strict == {(r["document_doi"], r["href_doi"]) for r in ids if r["href_doi"]},
            "Inconsistent DOI projection",
        )
        require(
            all(
                r["link_routes"] != "not_queried" and r["object_routes"] != "not_queried"
                for r in ids
            ),
            "Incomplete supplementary lookup",
        )
        rows.extend(dict(frame=pos, **r) for r in ids)
        fields[pos] = dict(Counter(r["identifier_state"] for r in ids))
    groups = Counter(r["identifier_state"] for r in rows)
    require(
        groups == {"same_doi": 298, "same_pmid": 1, "different_doi": 1},
        "Unexpected ID distributions",
    )
    bad = next(r for r in rows if r["identifier_state"] == "different_doi")
    pm = next(r for r in rows if r["identifier_state"] == "same_pmid")
    require(
        bad["file"] == "D057.xml"
        and links[bad["href_doi"], bad["document_doi"]] == ["Crossref", "MED"]
        and (bad["object_dois"], bad["document_doi"]) not in links
        and bad["object_routes"] == "no_candidate",
        "Different article evidence",
    )
    require(
        pm["pmid"] == people[pm["object_dois"]]["article_pmid"] == "23565104"
        and pm["file"] == "D069.xml",
        "Different MED mapping",
    )
    require(
        len(people) == 330
        and len(data["crossref"]) == 630
        and all(r["status"] == 200 for r in data["crossref"].values()),
        "Failed service lookup",
    )
    return dict(
        sources=check_portability(),
        by_sample=fields,
        records=len(rows),
        target_dois=len(people),
        notices=data["meta"]["n_notices"],
        class_sizes=dict(groups),
        conflict=bad,
        mapped=pm,
    ), rows


def verify(dest=None):
    z = {}
    for key, func in (("history", archive), ("identifiers", check_ids)):
        z[key], rows = func()
        if dest:
            with (dest / (key + ".csv")).open("x", encoding="utf-8-sig", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
                w.writeheader()
                w.writerows(rows)
    z["digests"] = {
        str(p.relative_to(EX)): sha256(p.read_bytes()).hexdigest()
        for d in (web.ARCHIVE, rel.OUT)
        for p in sorted(d.iterdir())
        if p.suffix in {".json", ".txt", ".csv"}
    }
    return z


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--rows", type=Path)
    args = p.parse_args()
    result = verify(args.rows)
    require(read(EXPECTED) == result, "Supplementary checks changed")
    print(
        "Archive observations",
        result["history"]["comparisons"],
        "identifier checks",
        result["identifiers"]["class_sizes"],
    )
