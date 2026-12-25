"""Attach external assignments to completed rankings for retrospective inspection only."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

from passage_check import EX, key, read
from passage_check import check as excerpts
from primer_check import check as primers
from section_check import check as sections

from noticetrace.locate import material, rank
from noticetrace.locate_input import restore
from noticetrace.locate_report import render


def view(group):
    if group == "excerpts":
        src = "passages/counts.json"
        snap = "mentions/lookup.json"
        check = excerpts
    elif group == "primers":
        src = "primers/counts.json"
        snap = "primers/lookup.json"
        check = primers
    else:
        src = "sections/masked.json"
        snap = "digest/follow.json"
        check = sections
    features = restore(read(EX / src))
    ranked, details, links, _ = rank(features, read(EX / snap))
    data = material(features, {}, ranked, details, links)
    assigned = {key(r): r for r in check()[1] if r.get("variant", "masked") == "masked"}
    data["benchmark"] = group
    for r in data["rows"]:
        label = assigned[key(r)]
        if any(label[m + "_first"] != r[m + "_first"] for m in ("bm25", "overlap")):
            raise ValueError("Reference was prepared for a different ranking")
        r["ref"] = {
            t: str(label.get(t, ""))
            for t in ("eligible", "item_id", "assigned_ids", "bm25", "overlap")
        }
    data["identity"] = sha256(
        json.dumps(data, ensure_ascii=True, sort_keys=True).encode()
    ).hexdigest()
    return render(data)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", required=True, type=Path)
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for group in ("excerpts", "sections", "primers"):
        with (args.out / (group + ".html")).open("x", encoding="utf-8") as f:
            f.write(view(group))
