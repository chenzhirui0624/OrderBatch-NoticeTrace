"""Post hoc restrictions on title proposals. Retain the original list without changes."""

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

from noticetrace.leads import PREFIX, catalogue, normalize, screen

EX = Path(__file__).resolve().parents[1] / "examples/titles"


def order_notice(n, a):
    depth = min(len(a), len(n))
    if n[:depth] > a[:depth]:
        return "after"
    if n[:depth] < a[:depth]:
        return "before"
    return "same_day" if depth == 3 else "unresolved"


def check_titles():
    dates = {
        r["DOI"].lower(): r["published"]["date-parts"][0]
        for j in json.loads((EX / "records.json").read_text(encoding="utf-8"))
        for r in j["records"]
    }
    with (EX / "inspection.csv").open(encoding="utf-8-sig", newline="") as f:
        reviewed = {(r["article_doi"], r["notice_doi"]): r for r in csv.DictReader(f)}
    with (EX.parent / "technical/title_exceptions.csv").open(encoding="utf-8-sig", newline="") as f:
        extra = {(r["article_doi"], r["notice_doi"]): r for r in csv.DictReader(f)}
    originals = defaultdict(list)
    for j, a, y, t, s in catalogue(EX / "catalogue.csv"):
        if s and not PREFIX.match(s):
            originals[j, s].append((a, y))
    rows = []
    for r in screen(EX / "catalogue.csv")[0]:
        n = r["notice_doi"]
        base = PREFIX.sub("", normalize(r["notice_title"]))
        words = len(base.split())
        choices = [a for a, y in originals[r["journal"], base] if y <= r["notice_year"]]
        a = choices[0] if len(choices) == 1 else ""
        if (a if words >= 5 else "") != r["possible_article_doi"]:
            raise ValueError("Mismatch with original screen")
        paper = reviewed.get((a, n), {}) if words >= 5 else {}
        post = extra.get((a, n), {})
        rows.append(
            dict(
                id=paper.get("case_id", ""),
                post_hoc_source=post.get("source_url", ""),
                extra_assessment=post.get("assessment", ""),
                notice=n,
                words=words,
                unique_candidate=a,
                notice_date=json.dumps(dates[n]),
                article_date=json.dumps(dates[a]) if a else "",
                date_order=order_notice(dates[n], dates[a]) if a else "",
                observed=paper.get("assessment", ""),
                baseline=r["status"],
            )
        )

    def group(sub):
        return dict(
            count=len(sub),
            support=dict(Counter(r["observed"] or "unreviewed" for r in sub)),
            dates=dict(Counter(r["date_order"] for r in sub)),
        )

    results = {
        str(cut): group([r for r in rows if r["unique_candidate"] and r["words"] >= cut])
        for cut in (1, 3, 5, 6, 8, 10)
    }
    results["require_after"] = group(
        [r for r in rows if r["baseline"] == "lead" and r["date_order"] == "after"]
    )
    results["extra"] = {
        r["notice"]: r["unique_candidate"]
        for r in rows
        if r["extra_assessment"] == "supported" and not r["observed"]
    }
    return results, rows


if __name__ == "__main__":
    print(json.dumps(check_titles()[0], indent=2))
