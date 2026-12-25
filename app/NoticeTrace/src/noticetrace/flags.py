"""Record exceptional update evidence without inferring status or suppressing candidate DOIs."""

from collections import Counter, defaultdict

from .audit import TYPES
from .collect import doi

FIELDS = (
    "article_doi",
    "notice_doi",
    "article_pmid",
    "notice_pmid",
    "flag",
    "object",
    "field",
    "entry",
    "raw_type",
    "raw_target",
    "source",
)
LABELS = {
    "mixed_labels": ("Different labels on the same link", "同一关系的更新标签有分歧"),
    "cross_index_status": (
        "Check correction and status labels across indexes for this pair",
        "同一对文献的更正与状态标签跨库并存",
    ),
    "notice_update": ("The notice has its own update", "公告本身另有更新"),
    "article_status": ("Check the paper’s status", "核对原论文状态"),
}
SERIOUS = {
    "retraction",
    "withdrawal",
    "expression_of_concern",
    "partial_retraction",
    "removal",
    "reinstatement",
}
MED_STATUS = {
    "retraction in",
    "expression of concern in",
    "partial retraction in",
    "republished in",
}


# Keep the direction of each relation. A retraction *of the notice itself*
# or of a different article is not a status label for the pair being inspected.
PAIR_STATUS = {"retraction", "partial_retraction", "expression_of_concern", "withdrawal"}
MED_PAIRS = {
    "article": {"retraction in", "partial retraction in", "expression of concern in"},
    "notice": {"retraction of", "partial retraction of", "expression of concern for"},
}
MED_ERRATUM = {"article": "erratum in", "notice": "erratum for"}


def cross_index(base, crossref, med):
    """Return only the evidence for opposite families on the same identifier pair."""
    kinds = {kind for kind, _ in crossref}
    roles = {role for role, _ in med}
    # Handle mixed-label arrays and repeated updates without choosing a winner.
    qualifying = set()
    supporting = set()
    if kinds & TYPES and "status" in roles:
        qualifying.update(TYPES)
        supporting.add("status")
    if kinds & PAIR_STATUS and "erratum" in roles:
        qualifying.update(PAIR_STATUS)
        supporting.add("erratum")
    for kind, record in crossref:
        if kind in qualifying:
            yield {**record, "flag": "cross_index_status"}
    for role, record in med:
        if role in supporting:
            yield dict(**base, flag="cross_index_status", **record)


def entries(snapshot, key, field):
    record = snapshot["crossref"].get(key, {})
    edges = record.get(field)
    if (
        not key
        or record.get("status") != 200
        or doi(record.get("DOI")) != key
        or not isinstance(edges, list)
        or not all(isinstance(edge, dict) for edge in edges)
    ):
        return
    for i, edge in enumerate(edges, 1):
        yield dict(
            field=field,
            entry=str(i),
            raw_type=str(edge.get("type") or ""),
            raw_target=str(edge.get("DOI") or ""),
            source=str(edge.get("source") or ""),
        )


def evidence(snapshot, row):
    """Inspect paired records, and also the notice's own updated-by direction."""
    base = {k: row[k] for k in FIELDS[:4]}
    a, n = row["article_doi"], row["notice_doi"]
    same = []
    for side, key, target, field in [
        ("article", a, n, "updated-by"),
        ("notice", n, a, "update-to"),
    ]:
        for rec in entries(snapshot, key, field):
            kind = rec["raw_type"].strip().lower()
            if side == "article" and kind in SERIOUS:
                yield dict(**base, flag="article_status", object=side, **rec)
            if target and key != target and doi(rec["raw_target"]) == target and kind:
                same.append((kind, dict(**base, flag="mixed_labels", object=side, **rec)))
    labels = {k for k, _ in same}
    if labels & TYPES and labels - TYPES:
        for _, record in same:
            yield record
    for rec in entries(snapshot, n, "updated-by"):
        yield dict(**base, flag="notice_update", object="notice", **rec)
    med = []
    for side, group in [("article", "articles"), ("notice", "notices")]:
        records = snapshot.get("med", snapshot.get(group, {}))
        record = records.get(row[side + "_pmid"], {})
        for i, edge in enumerate(record.get("relations", []), 1):
            raw = str(edge.get("type") or "")
            label = raw.strip().lower()
            other = row["notice_pmid" if side == "article" else "article_pmid"]
            target = str(edge.get("id", ""))
            if (
                edge.get("source") == "MED"
                and other
                and other == target
                and row[side + "_pmid"]
                and row[side + "_pmid"] != other
                and (label == MED_ERRATUM[side] or label in MED_PAIRS[side])
            ):
                role = "erratum" if label == MED_ERRATUM[side] else "status"
                med.append(
                    (
                        role,
                        dict(
                            object=side,
                            field="MED",
                            entry=str(i),
                            raw_type=raw,
                            raw_target=target,
                            source="MED",
                        ),
                    )
                )
            if edge.get("source") != "MED" or not (
                label in MED_STATUS or (side == "notice" and label in {"erratum in", "update in"})
            ):
                continue
            yield dict(
                **base,
                flag="article_status" if side == "article" else "notice_update",
                object=side,
                field="MED",
                entry=str(i),
                raw_type=raw,
                raw_target=str(edge.get("id") or ""),
                source="MED",
            )
    yield from cross_index(base, same, med)


def inspect(snapshot, rows):
    details = []
    flagged = []
    counts = Counter()
    for row in rows:
        records = list(evidence(snapshot, row))
        details.extend(records)
        names = sorted({e["flag"] for e in records})
        counts.update(names)
        flagged.append(dict(row, _flags=" ".join(names), _details=records))
    stats = dict(
        flagged_pairs=sum(bool(r["_flags"]) for r in flagged),
        kinds={kind: counts[kind] for kind in LABELS},
    )
    return details, flagged, stats


def notes(snapshot, rows):
    result = defaultdict(set)
    for row in rows:
        for rec in evidence(snapshot, row):
            result[row["article_doi"], row["notice_doi"]].add(rec["flag"])
    return {k: " ".join(sorted(v)) for k, v in result.items()}
