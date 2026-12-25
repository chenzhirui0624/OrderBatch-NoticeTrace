"""Compare a printed DOI with the resolver actions over its bounding-box centre.

The optional converter produces a small JSON file. This module never opens the
documents, dereferences a URI or chooses the true target of a notice.
"""

import math
import re
from collections import Counter

from .collect import doi

TOKEN = re.compile(
    r"(?:doi:|https?://(?:dx\.)?doi\.org/)?(10\.\d{4,9}/[-._;():a-z0-9]+)[.,]?", re.I | re.ASCII
)
RESULT_FIELDS = (
    "file",
    "document_doi",
    "page",
    "word",
    "printed",
    "destinations",
    "state",
    "centre_x",
    "centre_y",
)
LEDGER_FIELDS = (
    "file",
    "document_doi",
    "status",
    "words",
    "self_words",
    "other_words",
    "same",
    "different",
    "ambiguous",
    "unobserved",
)
STATES = ("same", "different", "ambiguous", "unobserved")


def printed(token):
    """A conservative one-word heuristic. Terminal periods and commas are excluded."""
    match = TOKEN.fullmatch(token)
    return doi(match[1].rstrip(".,")) if match else ""


def resolver(url):
    if not isinstance(url, str) or not re.match(r"^https?://(?:dx\.)?doi\.org/", url, flags=re.I):
        return ""
    return doi(url)


def check_box(record):
    if (
        not isinstance(record, dict)
        or not doi(record.get("doi"))
        or record["doi"] != doi(record["doi"])
    ):
        raise ValueError("Expected a normalized identifier")
    box = record.get("box")
    if (
        not isinstance(box, list)
        or len(box) != 4
        or not all(type(v) in (int, float) and abs(v) < 10**8 and math.isfinite(v) for v in box)
    ):
        raise ValueError("Expected four finite coordinates")
    x, y, u, v = box
    if not (x < u and y < v):
        raise ValueError("Expected a nonempty rectangle")
    return box


def compare(data):
    if (
        not isinstance(data, dict)
        or data.get("schema") != "noticetrace.pdf.1"
        or not isinstance(data.get("documents"), list)
        or not data["documents"]
    ):
        raise ValueError("Expected a nonempty noticetrace.pdf.1 projection")
    out, ledger, seen = [], [], set()
    for doc in data["documents"]:
        if (
            not isinstance(doc, dict)
            or not isinstance(doc.get("file"), str)
            or not doc["file"].strip()
            or doc["file"] in seen
        ):
            raise ValueError("Expected a unique filename per document")
        name = doc["file"]
        seen.add(name)
        n = doi(doc.get("document_doi"))
        words, actions = doc.get("words"), doc.get("actions")
        flag = doc.get("status")
        if (
            not n
            or not isinstance(words, list)
            or not isinstance(actions, list)
            or flag not in ("read", "unavailable", "unsupported", "failed")
            or (flag != "read" and (words or actions))
        ):
            raise ValueError("Incomplete or contradictory document projection")
        positions = [(a["doi"], box) for a in actions for box in [check_box(a)]]
        counts = Counter()
        for j, r in enumerate(words, 1):
            x, y, u, v = check_box(r)
            display = r["doi"]
            if display == n:
                counts["self"] += 1
                continue
            cx, cy = (x + u) / 2, (y + v) / 2
            targets = {
                d
                for d, (left, top, right, bottom) in positions
                if left <= cx <= right and top <= cy <= bottom
            }
            state = (
                "unobserved"
                if not targets
                else "ambiguous"
                if len(targets) > 1
                else "same"
                if display in targets
                else "different"
            )
            counts[state] += 1
            out.append(
                dict(
                    file=name,
                    document_doi=n,
                    page="1",
                    word=str(j),
                    printed=display,
                    destinations=" | ".join(sorted(targets)),
                    state=state,
                    centre_x=f"{cx:.6f}",
                    centre_y=f"{cy:.6f}",
                )
            )
        ledger.append(
            dict(
                file=name,
                document_doi=n,
                status=flag,
                words=str(len(words)),
                self_words=str(counts["self"]),
                other_words=str(len(words) - counts["self"]),
                **{s: str(counts[s]) for s in STATES},
            )
        )
    return out, ledger
