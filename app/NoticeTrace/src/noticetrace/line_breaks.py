"""Optional, conservative two-piece layout check. Keep both observations."""

import re

from .pdf_links import check_box

JOIN_FIELDS = ("layout", "first_print", "second_print", "first_actions", "second_actions")
PREFIX = re.compile(r"10\.3389/[a-z]+\.")
TAIL = re.compile(r"[0-9]{4}\.[0-9]+")


def covers(doc, box):
    x, y, u, v = box
    return [
        a
        for a in doc["actions"]
        if a["box"][0] <= (x + u) / 2 <= a["box"][2] and a["box"][1] <= (y + v) / 2 <= a["box"][3]
    ]


def reconcile(data, lines, rows, ledger):
    """Update fresh result rows only, once the base projection passed compare()."""
    docs = {d["file"]: d for d in data["documents"]}
    if (
        not isinstance(lines, dict)
        or lines.get("schema") != "noticetrace.lines.1"
        or type(lines.get("files")) is not int
        or lines["files"] != len(docs)
        or not isinstance(lines.get("records"), list)
    ):
        raise ValueError("Expected matching noticetrace.lines.1 observations")
    candidates = {}
    for p in lines["records"]:
        if not isinstance(p, dict) or not isinstance(p.get("file"), str) or p["file"] not in docs:
            raise ValueError("Unmatched continuation file")
        doc = docs[p["file"]]
        pos = p.get("word")
        k = (doc["file"], str(pos))
        if (
            type(pos) is not int
            or not 1 <= pos <= len(doc["words"])
            or k in candidates
            or not isinstance(p.get("sha256"), str)
            or not re.fullmatch("[0-9a-f]{64}", p["sha256"])
            or p["sha256"] != doc.get("sha256")
        ):
            raise ValueError("Unmatched, duplicate or stale continuation")
        w = doc["words"][pos - 1]
        a, b = p.get("prefix"), p.get("continuation")
        if (
            a != w["doi"] + "."
            or not PREFIX.fullmatch(a)
            or not isinstance(b, str)
            or not TAIL.fullmatch(b)
            or w["doi"] == doc["document_doi"]
        ):
            raise ValueError("Unexpected printed DOI segments")
        box = check_box({"doi": a + b, "box": p.get("box")})
        x, y, _, v = w["box"]
        if box[0] < x and 0 < box[1] - y <= 3 * (v - y):
            candidates[k] = p
        else:
            candidates[k] = None
    files = {f["file"]: f for f in ledger}
    extras = {}
    result = []
    for row in rows:
        k = (row["file"], row["word"])
        p = candidates.get(k)
        row.update(
            layout="rejected" if k in candidates else "single",
            first_print=row["printed"],
            second_print="",
            first_actions=row["destinations"],
            second_actions="",
        )
        if p:
            d = docs[k[0]]
            summary = files[k[0]]
            full = p["prefix"] + p["continuation"]
            old = row["state"]
            summary[old] = str(int(summary[old]) - 1)
            if full == row["document_doi"]:
                summary["self_words"] = str(int(summary["self_words"]) + 1)
                summary["other_words"] = str(int(summary["other_words"]) - 1)
                continue
            extra = covers(d, p["box"])
            extras[k] = dict(box=p["box"], overlays=extra)
            first = set(row["destinations"].split(" | ")) - {""}
            second = {a["doi"] for a in extra}
            merged = first | second
            state = (
                "unobserved"
                if not first or not second
                else "ambiguous"
                if len(merged) != 1
                else "same"
                if full in merged
                else "different"
            )
            row.update(
                layout="joined",
                printed=full,
                first_print=p["prefix"],
                second_print=p["continuation"],
                second_actions=" | ".join(sorted(second)),
                destinations=" | ".join(sorted(merged)),
                state=state,
            )
            summary[state] = str(int(summary[state]) + 1)
        result.append(row)
    return result, extras
