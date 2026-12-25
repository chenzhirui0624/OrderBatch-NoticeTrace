"""Construct reduced queries and a separate answer key from a verified manual file.

Fleerackers et al. (2022), DOI 10.7910/DVN/WNDOFL v2.1, CC0. The original
file stays local. No excerpts, private notes or bylines in the outputs.
"""

import argparse
import csv
import json
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

from mentions_input import project as verify_content
from mentions_input import require

from noticetrace.collect import doi
from noticetrace.locate import project
from noticetrace.phrases import fold

BASE = Path(__file__).resolve().parents[1] / "examples"


def encoded(obj):
    return (json.dumps(obj, sort_keys=True, ensure_ascii=False, indent=2) + "\n").encode()


def extract(original, tab=None):
    require(
        verify_content(original, tab) == (BASE / "mentions/coded.csv").read_bytes(),
        "Manual fields disagree",
    )
    with original.open(encoding="utf-8-sig", newline="") as f:
        source = list(csv.DictReader(f))
    if tab:
        # The tabular export quotes and escapes newlines and embedded quotation marks.
        lines = tab.read_text(encoding="utf-8-sig").splitlines()
        j = lines[0].split("\t").index("MentionExcerpt")
        require(len(lines) == len(source) + 1, "Changed TAB count")
        for row, line in zip(source, lines[1:]):
            cell = line.split("\t")[j]
            require(
                row["MentionExcerpt"] == (json.loads(cell) if cell else ""),
                "Excerpt differs in TAB",
            )
    return [r for r in source if r["ResearchMentioned"] == "1"]


def prepare(original, tab=None):
    source = extract(original, tab)
    meta = json.loads((BASE / "passages/titles.json").read_text(encoding="utf-8"))
    articles = meta["articles"]
    require(set(articles) == {doi(r["identifier"]) for r in source} - {""}, "Title DOI set changed")
    ids = {u: f"S{i:03}" for i, u in enumerate(sorted({r["URL"] for r in source}), 1)}
    passages = defaultdict(dict)
    articles_in_story = defaultdict(set)
    for r in source:
        story = ids[r["URL"]]
        text = r["MentionExcerpt"]
        key = fold(text)
        require(key, "Blank excerpt")
        passages[story][key] = text
        a = doi(r["identifier"])
        if a:
            articles_in_story[story].add(a)
    choices = {}
    for story, group in passages.items():
        # Stable arbitrary order, independent of source-row and identifier order.
        choices[story] = {
            k: f"P{i:03}"
            for i, k in enumerate(sorted(group, key=lambda key: sha256(key.encode()).digest()), 1)
        }
    inputs = [
        (s, a, articles[a]["title"]) for s, papers in articles_in_story.items() for a in papers
    ]
    excerpts = [
        (s, choices[s][key], text) for s in articles_in_story for key, text in passages[s].items()
    ]
    features, _ = project(inputs, excerpts)
    answers = []
    for r in source:
        story = ids[r["URL"]]
        answers.append(
            dict(
                item_id="F" + r["gold_id"].zfill(3),
                story_id=story,
                passage_id=choices[story][fold(r["MentionExcerpt"])],
            )
        )
    return {"counts.json": features, "key.json": answers}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manual", type=Path)
    p.add_argument("--tab", type=Path)
    p.add_argument(
        "--out", type=Path, help="Optional new folder. Without it, check the stored files."
    )
    args = p.parse_args()
    files = prepare(args.manual, args.tab)
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
    for name, v in files.items():
        data = encoded(v)
        if args.out:
            (args.out / name).write_bytes(data)
        else:
            require(
                data == (BASE / "passages" / name).read_bytes(), "Projection disagrees: " + name
            )
        print(name, sha256(data).hexdigest())
