"""Check the PDFs and both geometric comparisons using stored measurements only."""

import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path

from pathways_input import GROUPS, OUT, relations
from pdf_collect import FILE, probes
from pdf_geometry import selection
from verify_v4 import assessment, read, require, write

from noticetrace.pdf_review import report

HERE = Path(__file__).resolve().parent
EXPECTED = HERE / "geometry_totals.json"


def document_candidates():
    known = {}
    for group in GROUPS:
        for r in assessment(group):
            known[r["id"]] = set(r["typed_targets"].split("|") + r["html_button"].split("|")) - {""}
        for x in relations(group):
            known[x["file"][:-4]].update(set(x["object_dois"].split(" | ")) - {""})
    return known


def extraction():
    old = read(FILE)["rows"]
    source = []
    for r, base in zip(old, probes()):
        require(all(r[k] == v for k, v in base.items()), "PDF candidates changed")
        keys = {r["doi"], *r["candidates"]}
        require(r["receipt"]["status"] == 200 and r["pages"] > 0, "Unexpected primary failure")
        row = dict(
            id=r["id"], frame=r["frame"], notice=r["doi"], url=r["receipt"]["url"], pages=r["pages"]
        )
        for key in ("pypdf", "poppler", "glyph_test", "uri"):
            require(set(r[key]) <= keys, "Unknown target token")
            row[key] = "|".join(r[key])
        source.append(row)
    require(len(source) == len(old) == 74, "Early study changed")
    return {
        group: {
            k: sum(r[k] == r["poppler"] for r in source if r["id"].startswith("M") == keep)
            for k in ("pypdf", "glyph_test", "uri")
        }
        for group, keep in [("multiple", True), ("other", False)]
    }, source


def profile(data, first):
    known = document_candidates()
    docs = data["documents"]
    group = list(selection(first))
    require(len(group) == len(docs), "Missing PDF")
    prior = {x["id"]: x for x in read(FILE)["rows"]}
    receipts = []
    for x, r in zip(group, docs):
        k = x["id"]
        q = r["receipts"][-1]
        require(
            (x["doi"], x["frame"], k + ".pdf") == (r["document_doi"], r["frame"], r["file"]),
            "PDF order changed",
        )
        require(
            all(a["url"].endswith("/" + x["doi"] + "/pdf") for a in r["receipts"]),
            "Different source",
        )
        if first:
            require(q == prior[k]["receipt"], "Different baseline response")
        if r["status"] != "unavailable":
            require(q["status"] == 200 and q["sha256"] == r["sha256"], "File digest inconsistent")
        receipts.append(
            dict(
                frame=r["frame"],
                id=k,
                url=q["url"],
                attempts=len(r["receipts"]),
                http=q["status"],
                sha256=q["sha256"],
            )
        )
    output = {}
    for label in ["all", "frontiers"]:
        m, files, rows, details = report(data, label)
        active = [r for r in rows if r["in_profile"] == "yes"]

        def pertinent(r):
            return bool(
                ({r["printed"]} | set(r["destinations"].split(" | "))) & known[r["file"][:-4]]
            )

        def subset(r):
            selected = [x for x in r if x["state"] in ("same", "different")]
            return dict(
                words=len(r),
                counts=dict(Counter(x["state"] for x in r)),
                assessed=len(selected),
                documents=len({x["file"] for x in selected}),
                conflicts=len({x["file"] for x in r if x["state"] == "different"}),
            )

        output[label] = dict(
            **m,
            pertinent=subset([r for r in active if pertinent(r)]),
            files_with_words=len({r["file"] for r in active}),
            by_frame={
                f: subset(
                    [
                        r
                        for r in active
                        if r["file"][:-4] in {g["id"] for g in group if g["frame"] == f}
                    ]
                )
                for f in sorted({x["frame"] for x in group})
            },
        )
    for r, f in zip(receipts, files):
        r.update(f)
    for r in rows:
        r["candidate_overlap"] = int(pertinent(r))
    output["disagreements"] = [r for r in details if r["state"] == "different"]
    output["retried"] = sum(t["attempts"] > 1 for t in receipts)
    output["versions"] = {k: data[k] for k in ("pypdf", "poppler")}
    return output, receipts, rows


def verify(dest=None):
    meta = {}
    meta["pdf"], early = extraction()
    if dest:
        write(dest / "pdf_cues.csv", early)
    paths = [FILE]
    for group in (74, 334):
        path = OUT / f"geometry_{group}.json"
        paths.append(path)
        summary, doc, rows = profile(read(path), group == 74)
        meta[str(group)] = summary
        if dest:
            write(dest / f"geometry_{group}.csv", rows)
            write(dest / f"geometry_{group}_files.csv", doc)
    meta["digests"] = {p.name: sha256(p.read_bytes()).hexdigest() for p in paths}
    return meta


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rows", type=Path)
    args = p.parse_args()
    result = verify(args.rows)
    require(read(EXPECTED) == result, "Different samples or PDF comparisons")
    print(
        "Non-self, assessable, discrepant words",
        [
            (
                k,
                result[k]["all"]["non_self"],
                result[k]["all"]["assessable_words"],
                result[k]["all"]["counts"].get("different", 0),
            )
            for k in ("74", "334")
        ],
    )
