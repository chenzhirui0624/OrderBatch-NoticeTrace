"""Offline cross-check and sensitivity analysis for the two distributed snapshots."""

import hashlib
import json
from collections import Counter
from pathlib import Path

from noticetrace.audit import audit, summarize
from noticetrace.collect import read_pairs

ROOT = Path(__file__).resolve().parents[1]


def verify(name):
    path = ROOT / "examples" / (name + ".json")
    data = json.loads(path.read_text(encoding="utf-8"))
    rows, excl = audit(data)
    stats = summarize(rows, excl)
    stats["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    records = data["crossref"]
    if not all(
        r.get("status") == 200 and r.get("DOI", "").lower() == k for k, r in records.items()
    ):
        raise ValueError("Missing or mismatched Crossref response in fixed example")
    if name == "external":
        expected = set(read_pairs(ROOT / "examples/external.csv"))
        if {(r["article_doi"], r["notice_doi"]) for r in rows} != expected or len(rows) != 32:
            raise ValueError("External pair set mismatch")
    elif len(rows) != 110 or len(excl) != 1:
        raise ValueError("Unexpected primary frame")
    results = {}
    for side, other, field in (
        ("article", "notice", "updated-by"),
        ("notice", "article", "update-to"),
    ):
        # Set membership computed separately from the production row matcher.
        edges = {
            k: [(edge["DOI"].lower(), edge["type"].lower()) for edge in rec[field]]
            for k, rec in records.items()
        }
        typed = {
            (k, v)
            for k, targets in edges.items()
            for v, typ in targets
            if typ in {"correction", "erratum", "corrigendum"}
        }
        observed = [(r[side + "_doi"], r[other + "_doi"]) for r in rows]
        if any(
            ((u, v) in typed) != (r["cr_" + side] == "match") for (u, v), r in zip(observed, rows)
        ):
            raise ValueError("Projected edge set disagrees with pair classifier")
        results[side] = {
            "typed_exact": sum((u, v) in typed for u, v in observed),
            "literal_correction_exact": sum((v, "correction") in edges[u] for u, v in observed),
            "first_entry_typed_exact": sum(
                bool(edges[u])
                and edges[u][0][0] == v
                and edges[u][0][1] in {"correction", "erratum", "corrigendum"}
                for u, v in observed
            ),
            "raw_entries_across_rows": sum(len(edges[u]) for u, _ in observed),
            "rows_with_multiple_distinct_targets": sum(
                len({v for v, _ in edges[u]}) > 1 for u, _ in observed
            ),
        }
    stats["sensitivity"] = results
    stats["response_status"] = dict(Counter(str(r["status"]) for r in records.values()))
    stats["med_records"] = (
        len(data["med"]) if "med" in data else len(data["articles"]) + len(data["notices"])
    )
    stats["assessable_med_pairs"] = sum(
        all(r[k] not in {"unresolved", "unavailable"} for k in ("epmc_article", "epmc_notice"))
        for r in rows
    )
    return stats


if __name__ == "__main__":
    actual = {name: verify(name) for name in ("may2024", "external")}
    print(json.dumps(actual, indent=2, sort_keys=True))
    saved = ROOT / "validation/expected.json"
    if actual != json.loads(saved.read_text(encoding="utf-8")):
        raise SystemExit("Fixed example output differs from the archived expectations")
