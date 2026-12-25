"""Post hoc component comparison. No third-party CLI, title check or network calls.

By default this recomputes the comparison from retained classification outputs.
Pass --checkout PATH to verify and run citecheck 0.2.0's unmodified
_classify_updates directly. The only fields passed are DOI and updated-by.
Differences in output granularity are intentional and are not product errors.
"""

import argparse
import csv
import json
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

COMMIT = "f7f167e2a138a414a05254deff75e72b1981d89a"
HASHES = {
    "__init__.py": "66de4e74dbb5ea742e04f1bd5ef76343d81e4233f709fdc80b5cb30553112a33",
    "_version.py": "e332afc376de66259bb8fe02762a338bcee1822887e834369397fb56bee353f2",
    "core.py": "0133824545c2336c0436f50b6e4bdfb34142c53e232cd4beb61a4f56c51b25ab",
    "parsers.py": "210bf9b6a3149191d9231b23fd6e33dbd8b1160f257e87f0fbb52dfeccf808e0",
}
VAL = Path(__file__).resolve().parent
EX = VAL.parent / "examples"
ARCHIVE = VAL / "citecheck_projection.json"
FRAMES = ("calendar_discovery", "publisher", "cohort", "communication")


def load_classifier(path):
    root = path.resolve()
    package = root / "citecheck"
    for file, digest in HASHES.items():
        if sha256((package / file).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Expected hyeonjoong/citecheck at {COMMIT} (LF endings)")
    sys.path.insert(0, str(root))
    from citecheck import core

    if Path(core.__file__).resolve() != package / "core.py":
        raise ValueError("Incorrect component import")
    return core._classify_updates


def inputs(folder):
    d = EX / folder
    snap = json.loads((d / "follow.json").read_text(encoding="utf-8"))
    with (d / "reference.csv").open(encoding="utf-8", newline="") as f:
        refs = {(r["article_doi"], r["notice_doi"]) for r in csv.DictReader(f)}
    records = {}
    for s in snap["seeds"]:
        a = s["article_doi"]
        if not s["cr_usable"]:
            raise ValueError("A failed lookup requires changing the paired comparison")
        raw = snap["crossref"][a]
        records[a] = {k: raw[k] for k in ("DOI", "updated-by")}
    return snap, refs, records


def readout(check, records):
    values = {}
    for a, rec in records.items():
        hits = [
            (target or "").strip().lower()
            for _, _, target, code in check(rec)
            if code == "correction"
        ]
        if len(hits) > 1:
            raise ValueError("Classifier no longer reports once per correction code")
        if hits:
            values[a] = hits[0]
    return values


def stats(folder, hits):
    snap, refs, records = inputs(folder)
    cc = {(a, n) for a, n in hits.items() if n}
    nt = {(r["article_doi"], r["notice_doi"]) for r in snap["discovery"] if "Crossref" in r["via"]}
    matches = {a for a, n in nt}
    if set(hits) - set(records):
        raise ValueError("Unknown identifier")
    differences = Counter()
    for a, n in sorted((refs & nt) - cc):
        if (a, hits.get(a)) in nt:
            differences["different_candidate"] += 1
        elif a not in hits:
            differences["no_alert"] += 1
        else:
            differences["unmatched_target"] += 1
    return dict(
        inputs=len(records),
        reference_pairs=len(refs),
        citecheck_alert_papers=len(hits),
        nt_alert_papers=len(matches),
        papers_disagree=len(matches ^ set(hits)),
        citecheck_distinct_targets=len(cc),
        nt_distinct_targets=len(nt),
        common_links=len(cc & nt),
        cc_only=len(cc - nt),
        nt_only=len(nt - cc),
        cc_reference=len(cc & refs),
        nt_reference=len(nt & refs),
        multi_target_articles=sum(v > 1 for v in Counter(a for a, n in nt).values()),
        discrepancies_on_reference=dict(differences),
    )


def generate(path, frames=FRAMES):
    check = load_classifier(path)
    data = {f: readout(check, inputs(f)[2]) for f in frames}
    return dict(
        commit=COMMIT,
        component="citecheck.core._classify_updates",
        correction_outputs=data,
        results={f: stats(f, v) for f, v in data.items()},
    )


def verify(path=None):
    meta = json.loads(ARCHIVE.read_text(encoding="utf-8"))
    if meta["commit"] != COMMIT or set(meta["correction_outputs"]) != set(FRAMES):
        raise ValueError("Inconsistent comparison inputs")
    if path and generate(path) != meta:
        raise ValueError("Pinned component returned different results")
    for f in FRAMES:
        if stats(f, meta["correction_outputs"][f]) != meta["results"][f]:
            raise ValueError("Inconsistent comparison counts")
    return meta["results"]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--checkout",
        type=Path,
        help="Optional trusted local checkout of hyeonjoong/citecheck at " + COMMIT,
    )
    p.add_argument("--out", type=Path, help="New raw readout and counts from the checkout")
    args = p.parse_args()
    if args.out:
        if not args.checkout:
            p.error("--out requires --checkout")
        data = generate(args.checkout)
        with args.out.open("x", encoding="utf-8") as f:
            json.dump(data, f, indent=2, sort_keys=True)
            f.write("\n")
        print(data["results"])
    else:
        print(json.dumps(verify(args.checkout), indent=2, sort_keys=True))
