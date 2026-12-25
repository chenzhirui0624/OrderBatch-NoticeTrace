"""Make a local inspection view for the fixed editorial comparisons in Table S19."""

import argparse
import csv
import json
from collections import Counter
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

METHODS = ("single", "reverse", "two", "crossref", "med", "union")
STATS = (
    "alert_articles",
    "candidates",
    "matched_pairs",
    "unlisted",
    "missing",
    "represented_rows",
    "previously_unqueried_pairs",
    "gained_vs_single",
    "lost_vs_single",
)


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def prepare(pairs, methods):
    raw = read(pairs)
    scores = read(methods)
    require(
        tuple(r["method"] for r in scores) == METHODS, "Unexpected order of methods"
    )
    ordered = sorted(
        raw, key=lambda r: (r["source_rows"] == "0", r["article_doi"], r["notice_doi"])
    )
    links = {(r["article_doi"], r["notice_doi"]) for r in ordered}
    require(len(ordered) == len(links) == 202, "Expected 202 different pairs")
    require(len({a for a, _ in links}) == 186, "Article count changed")
    for a, n in links:
        require(
            a.startswith("10.") and n.startswith("10.") and a != n, "Invalid endpoints"
        )
    counts = Counter(r["comparison"] for r in ordered)
    require(
        counts == {"matched": 179, "missing": 17, "unlisted": 6}, "Expected Table S19"
    )
    require(
        sum(int(r["source_rows"]) for r in ordered) == 228, "Unexpected prompt counts"
    )
    ref = {i for i, r in enumerate(ordered) if int(r["source_rows"]) > 0}
    require(ref == set(range(196)), "Incorrect split between listed pairs and extras")
    rows = []
    groups = Counter()
    keys = [
        "article_doi",
        "notice_doi",
        "source_rows",
        "route",
        "med_mentions_without_pmid",
        "appeared_earlier",
        "diag_article_pmid",
        "diag_notice_pmid",
        "diag_crossref_from_article",
        "diag_crossref_from_notice",
        "diag_med_from_article",
        "diag_med_from_notice",
        "diag_returned_doi",
        "diag_concern",
    ]
    for i, r in enumerate(ordered):
        bits = "".join(r[m] for m in METHODS)
        require(set(bits) <= {"0", "1"}, "Each flag must be binary")
        require((bits[3:5] != "00") == (bits[-1] == "1"), "Union route differs")
        if i in ref:
            groups[bits] += 1
        rows.append([bits] + [r[k] for k in keys])
    s0 = {i for i in ref if rows[i][0][0] == "1"}
    for j, score in enumerate(scores):
        taken = {i for i in range(len(rows)) if rows[i][0][j] == "1"}
        hits = taken & ref
        check = (
            len({rows[i][1] for i in taken}),
            len(taken),
            len(hits),
            len(taken - ref),
            len(ref - hits),
            sum(int(rows[i][3]) for i in hits),
            sum(ordered[i]["appeared_earlier"] == "0" for i in hits),
            len(hits - s0),
            len(s0 - hits),
        )
        require(
            tuple(int(score[k]) for k in STATS) == check,
            "Table S19 differs: " + METHODS[j],
        )
    require(groups["111111"] == 138 and groups["000000"] == 17, "Group counts differ")
    return {"keys": ["pattern", *keys], "rows": rows, "scores": scores}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pairs", type=Path)
    p.add_argument("methods", type=Path)
    p.add_argument("destination", type=Path)
    p.add_argument("--english", action="store_true")
    p.add_argument("--home", default="", help="Optional relative link to a local guide")
    a = p.parse_args()
    if a.home:
        url = urlsplit(a.home)
        require(
            not (url.scheme or url.netloc or "\\" in a.home or a.home.startswith("/")),
            "Supply a relative home path",
        )
    content = (
        Path(__file__).with_name("prompt_view.template").read_text(encoding="utf-8")
    )
    payload = json.dumps(
        prepare(a.pairs, a.methods), ensure_ascii=False, separators=(",", ":")
    )
    for k, v in [
        ("LANG", "en" if a.english else "zh-CN"),
        (
            "TITLE",
            "Notice recovery by retrieval rule" if a.english else "编辑提醒与公告检索结果",
        ),
        (
            "HOME",
            (
                '<a href="'
                + escape(a.home, quote=True)
                + '">'
                + ("Guide" if a.english else "返回项目")
                + "</a>"
            )
            if a.home
            else "",
        ),
        ("DATA", payload.replace("<", "\\u003c")),
    ]:
        content = content.replace("@@" + k + "@@", v)
    style=Path(__file__).with_name("secondary.template").read_text(encoding="utf-8")
    content=content.replace("</style>",style+"</style>",1)
    a.destination.write_bytes(content.encode("utf-8"))
    print(a.destination.name, len(content))


if __name__ == "__main__":
    main()
