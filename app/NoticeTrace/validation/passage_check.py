"""Score locally, open the published assignments afterwards and evaluate at query level."""

import argparse
import csv
import json
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

from mentions_input import require
from passage_reference import reference

from noticetrace.collect import doi
from noticetrace.locate import rank

EX = Path(__file__).resolve().parents[1] / "examples"
DIR = EX / "passages"
METHODS = ("overlap", "bm25")
TARGET = Path(__file__).with_name("passage_totals.json")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(obj):
    return sha256(json.dumps(obj, sort_keys=True).encode("utf-8")).hexdigest()


def key(r):
    return r["story_id"], r["article_doi"]


def summarize(rows, heading):
    out = dict(
        group=heading,
        stories=len({r["story_id"] for r in rows}),
        queries=len(rows),
        choices=sum(r["choices"] for r in rows),
    )
    if not rows:
        return out
    expected = sum(Fraction(r["assigned"], r["choices"]) for r in rows)
    out.update(
        uniform_hits=round(float(expected), 4),
        uniform_percent=round(100 * float(expected / len(rows)), 2),
    )
    for method in METHODS:
        counts = Counter(r[method] for r in rows)
        for state in ("assigned", "other", "withheld"):
            out[method + "_" + state] = counts[state]
        out[method + "_second"] = sum(r[method + "_second"] for r in rows)
        out[method + "_opened"] = sum(r[method + "_opened"] for r in rows)
        out[method + "_fractional"] = round(sum(r[method + "_credit"] for r in rows), 4)
    return out


def status(x, accepted):
    return "assigned" if x in accepted else ("other" if x else "withheld")


def assign(row, r, positives, records):
    for m in METHODS:
        item = r[m + "_first"]
        picked = set(r[m + "_list"].split("|")) - {""}
        top = {d["passage_id"] for d in records if d[m + "_position"] == "1"}
        row[m] = status(item, positives)
        row[m + "_first"] = item
        row[m + "_state"] = r[m + "_state"]
        row[m + "_list"] = r[m + "_list"]
        row[m + "_second"] = int(bool(picked & positives))
        row[m + "_opened"] = len(picked)
        row[m + "_credit"] = round(len(top & positives) / len(top), 8) if top else 0


def check():
    inputs = read(DIR / "counts.json")
    follow = read(EX / "mentions/lookup.json")
    metadata = read(DIR / "titles.json")
    keys = set((EX / "mentions/origins.txt").read_text(encoding="utf-8").splitlines())
    require(set(metadata["articles"]) == keys, "Article title coverage changed")
    for q in inputs["queries"]:
        info = metadata["articles"][q["article_doi"]]
        request = metadata["requests"][info["request"]]
        require(
            info["title"] == q["title"] and request["status"] == (200 if info["title"] else 404),
            "Title status changed",
        )
    predictions = rank(inputs, follow)
    ranked, details, links, stats = predictions
    signature = digest(predictions)
    altered = dict(
        inputs,
        queries=[dict(q, candidates=q["candidates"][::-1]) for q in reversed(inputs["queries"])],
    )
    require(rank(altered, follow) == predictions, "Row order affected ranking")
    off = rank(inputs)[0]
    require([dict(r, notices="") for r in ranked] == off, "Notices altered a score")
    alternate = reference(inputs, ranked, details)
    # Only now do we read the assignment file.
    assignments = read(DIR / "key.json")
    with (EX / "mentions/coded.csv").open(encoding="utf-8-sig", newline="") as f:
        coded = {r["item_id"]: r for r in csv.DictReader(f) if r["mentioned"] == "1"}
    require(
        {r["item_id"] for r in assignments} == set(coded) and len(coded) == len(assignments),
        "Assignment rows changed",
    )
    assigned = defaultdict(set)
    sources = defaultdict(list)
    users = Counter()
    stories = {}
    pool = defaultdict(set)
    for a in assignments:
        row = coded[a["item_id"]]
        story = a["story_id"]
        require(
            stories.setdefault(story, row["item_url"]) == row["item_url"], "Inconsistent story URL"
        )
        pid = a["passage_id"]
        users[story, pid] += 1
        pool[story].add(pid)
        article = doi(row["identifier"])
        if article:
            assigned[story, article].add(pid)
            sources[story, article].append(row)
    require(len(set(stories.values())) == len(stories), "Repeated URL under different stories")
    require(set(assigned) == set(map(key, ranked)), "Incomplete query set")
    comparisons = defaultdict(list)
    for d in details:
        comparisons[key(d)].append(d)
    outcomes = []
    for r in ranked:
        k = key(r)
        story, article = k
        positives = assigned[k]
        original = sources[k]
        records = comparisons[k]
        require(
            {d["passage_id"] for d in records} == pool[story] and positives <= pool[story],
            "Candidate set changed",
        )
        subset = len(positives) < len(records)
        exact = int(r["title_terms"]) > 0 and any(
            d["passage_id"] in positives and d["overlap"] == r["title_terms"] for d in records
        )
        row = dict(
            story_id=story,
            article_doi=article,
            item_id="|".join(a["item_id"] for a in original),
            outlet=original[0]["outlet"],
            linked=int(any(a["linked"] == "1" for a in original)),
            notices=int(r["notices"]),
            choices=len(records),
            assigned=len(positives),
            assigned_ids="|".join(sorted(positives)),
            eligible=int(subset),
            full_terms=int(exact),
            reused=int(any(users[story, p] > 1 for p in positives)),
            title_terms=int(r["title_terms"]),
        )
        assign(row, r, positives, records)
        outcomes.append(row)
    primary = [r for r in outcomes if r["eligible"]]
    styles = [
        ("all choices", primary),
        ("with notice", [r for r in primary if r["notices"]]),
        ("without notice", [r for r in primary if not r["notices"]]),
        ("linked", [r for r in primary if r["linked"]]),
        ("unlinked", [r for r in primary if not r["linked"]]),
        ("incomplete title overlap", [r for r in primary if not r["full_terms"]]),
        ("unshared excerpt", [r for r in primary if not r["reused"]]),
        (
            "without repeated DOIs",
            [
                r
                for r in primary
                if sum(v["article_doi"] == r["article_doi"] for v in outcomes) == 1
            ],
        ),
        ("two passages", [r for r in primary if r["choices"] == 2]),
        ("three or more", [r for r in primary if r["choices"] >= 3]),
    ]
    for name in sorted({r["outlet"] for r in primary}):
        styles.append((name, [r for r in primary if r["outlet"] == name]))
    strata = [summarize(rows, name) for name, rows in styles]
    story = []
    for s in sorted({r["story_id"] for r in primary}):
        selected = [r for r in primary if r["story_id"] == s]
        story.append(summarize(selected, s))
    macro = {}
    for metric in ("uniform_hits", "overlap_assigned", "bm25_assigned"):
        if metric == "uniform_hits":
            fractions = [
                sum(
                    Fraction(r["assigned"], r["choices"])
                    for r in primary
                    if r["story_id"] == d["group"]
                )
                / d["queries"]
                for d in story
            ]
        else:
            fractions = [Fraction(d[metric], d["queries"]) for d in story]
        macro[metric] = round(100 * float(sum(fractions) / len(fractions)), 3)
    data = dict(
        plan_sha256=sha256((EX.parent / "docs/passage-plan.txt").read_bytes()).hexdigest(),
        score_sha256=signature,
        verified=alternate,
        passage_rows=len(assignments),
        distinct_per_story=sum(map(len, pool.values())),
        duplicate_groups=sum(v > 1 for v in users.values()),
        article_inputs=len(keys),
        titled=sum(bool(r["title"]) for r in metadata["articles"].values()),
        score_frame=stats,
        same_story_not_competing=sum(not r["eligible"] for r in outcomes),
        notice_not_competing=sum(not r["eligible"] and bool(r["notices"]) for r in outcomes),
        primary_notices=sum(r["notices"] for r in primary),
        primary_dois=len({r["article_doi"] for r in primary}),
        primary_states={m: dict(Counter(r[m + "_state"] for r in primary)) for m in METHODS},
        transitions=dict(Counter(r["overlap"] + " to " + r["bm25"] for r in primary)),
        by_story=macro,
        strata=strata,
    )
    return data, outcomes, strata, story


def write_csv(path, rows):
    with path.open("x", encoding="utf-8-sig", newline="") as stream:
        w = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    results, outcomes, strata, story = check()
    require(results == read(TARGET), "Passage expectations differ")
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        for stem, rows in [("queries", outcomes), ("strata", strata), ("stories", story)]:
            write_csv(args.out / ("passage_" + stem + ".csv"), rows)
    print(json.dumps(results, indent=2, sort_keys=True))
