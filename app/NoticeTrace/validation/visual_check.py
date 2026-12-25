"""Offline follow-up to the two news-figure leads, using aggregate measurements."""

import argparse
import csv
import json
import math
from collections import Counter
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "examples"
EX = BASE / "visual"
EXPECTED = HERE / "visual_totals.json"


def table(file):
    with file.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def require(ok, desc):
    if not ok:
        raise ValueError(desc)


def read(p):
    return json.loads(p.read_text(encoding="utf-8"))


def inspect():
    inputs = [
        EX / "receipts.json",
        EX / "legends.csv",
        EX / "measurements.json",
        HERE.parent / "docs/visual-plan.md",
    ]
    measured = read(inputs[2])
    require(len(read(inputs[0])) == 10, "Follow-up provenance")
    captions = measured["captions"]
    leads = {
        r["item_id"][:4]: r for r in table(BASE / "phrases/inspection.csv") if r["figure_to_check"]
    }
    require(set(leads) == set(captions) == {"G017", "G117"}, "Check both caption leads")
    pages = {r["page_id"]: r for r in read(BASE / "digest/observations.json")["pages"]}
    for name, r in captions.items():
        require(
            leads[name]["article_doi"] == r["doi"]
            and "Fig" + leads[name]["figure_to_check"] == r["figure"]
            and r["news_sha256"] == pages[name]["sha256"],
            "Wrong source or news digest",
        )
    report = []

    def add(case, panel, unit, variant, measure, a, b, c=""):
        report.append(
            dict(
                case=case,
                panel=panel,
                unit=unit,
                variant=variant,
                measure=measure,
                news=a,
                main_record=b,
                other=c,
            )
        )

    scores = {}
    for r in measured["panels"]:
        p, g, k = r["panel"], r["divisions"], r["record"]
        n, a, b, c, d, e = r["sums"]
        require(
            p in ("height", "SLA", "LeafN")
            and g in (6, 12, 24, 48)
            and k in ("now", "change")
            and g * g == n,
            "Unexpected panel",
        )
        corr = (n * e - a * b) / math.sqrt((n * c - a * a) * (n * d - b * b))
        require(-1 <= corr <= 1, "Undetermined correlation")
        group = scores.setdefault((p, g), {})
        require(k not in group, "Repeated comparison")
        group[k] = corr
    require(len(scores) == 12 and len(measured["panels"]) == 24, "Keep every scale")
    patterns = Counter()
    for (p, g), v in scores.items():
        patterns[
            p
            + "_"
            + (
                "main"
                if v["now"] > v["change"]
                else "tie"
                if v["now"] == v["change"]
                else "correction"
            )
        ] += 1
        add(
            "G017", p, "cell means", g, "r with digest", "", f"{v['now']:.6f}", f"{v['change']:.6f}"
        )
    seen = set()
    contrast = {}
    symbols = 0
    for r in table(inputs[1]):
        p, key, arrow = r["panel"], r["label"], r["article_arrow"]
        lab = (key + " " + arrow).strip()
        require((p, lab) not in seen, "Duplicate legend")
        seen.add((p, lab))
        d = measured["map"][p]
        n = d["coordinates"]
        require(n == sum(d["counts"].values()) == 243215, "Map coordinates")
        v = d["counts"][lab]
        prop = v * 100 / n
        require(r["news_legend"] == r["article_legend"], "Changed transcribed percentages")
        add(
            "G117",
            p,
            key,
            "legend",
            "percent",
            r["news_legend"],
            r["article_legend"],
            f"{prop:.4f}",
        )
        if arrow:
            require(arrow in ("↑", "↓") and r["news_arrow_visible"] == "0", "Symbol cue changed")
            symbols += 1
        if r["news_caption"]:
            for k in ("news_caption", "article_caption"):
                require(int(r[k]) == captions["G117"][k][key.lstrip("%")], "Caption discrepancy")
            add("G117", p, key, "caption", "percent", r["news_caption"], r["article_caption"], v)
            contrast[key] = dict(
                cells=v,
                computed=round(prop, 4),
                caption=int(r["news_caption"]),
                legend=int(r["news_legend"]),
            )
    require(
        symbols == 10 and len(seen) == 12 and set(contrast) == {"%urban", "%broadleaf"},
        "Incomplete comparison",
    )
    return dict(
        digests={p.name: sha256(p.read_bytes()).hexdigest() for p in inputs},
        map_targets=contrast,
        directional_symbols=symbols,
        closer=patterns,
        rows=len(report),
    ), report


def main():
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--rows", type=Path, help="new CSV path")
    arg.add_argument(
        "--initialize",
        action="store_true",
        help="create the expected file only if it does not exist",
    )
    args = arg.parse_args()
    result, records = inspect()
    if args.initialize:
        with EXPECTED.open("x", encoding="utf8") as f:
            f.write(json.dumps(result, sort_keys=True, indent=2) + "\n")
    require(read(EXPECTED) == result, "Recorded follow-up does not agree")
    if args.rows:
        with args.rows.open("x", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(records)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
