"""Second calculation from counts using algebraic rearrangement, without product imports."""

import math
from collections import defaultdict
from fractions import Fraction


def reference(features, ranked, details):
    observed = {(r["story_id"], r["article_doi"], r["passage_id"]): r for r in details}
    choices = {(r["story_id"], r["article_doi"]): r for r in ranked}
    seen = 0
    for q in features["queries"]:
        key = (q["story_id"], q["article_doi"])
        rows = q["candidates"]
        n = len(rows)
        volume = sum(r["length"] for r in rows) or 1
        # ln(1+(n-df+0.5)/(df+0.5)) = ln(2n+2) - ln(2df+1)
        # 2.2 f / (f + 0.3 + 0.9 L / avgL) = 22 f T / (10 f T + 3 T + 9 n L).
        per = {r["passage_id"]: [] for r in rows}
        for values in zip(*(r["tf"] for r in rows)):
            df = len(values) - values.count(0)
            weight = math.log(2 * n + 2) - math.log(2 * df + 1)
            for rec, f in zip(rows, values):
                if f:
                    ratio = Fraction(
                        22 * f * volume, 10 * f * volume + 3 * volume + 9 * n * rec["length"]
                    )
                    per[rec["passage_id"]].append(weight * ratio)
        for pid, values in per.items():
            entry = observed[(*key, pid)]
            if abs(float(entry["bm25"]) - sum(sorted(values))) > 1.1e-12 or int(
                entry["overlap"]
            ) != len(values):
                raise ValueError("Score differs from alternative computation")
            seen += 1
        for method, metric in (("bm25", sum), ("overlap", len)):
            leading = defaultdict(list)
            for pid, values in per.items():
                value = metric(values)
                if value > 0:
                    leading[value].append(pid)
            ordered = sorted(leading, reverse=True)
            groups = []
            for value in ordered:
                if groups and abs(value - groups[-1][0]) < 1e-12:
                    groups[-1][1].extend(leading[value])
                else:
                    groups.append((value, leading[value]))
            expected = groups[0][1] if groups else []
            winner = expected[0] if len(expected) == 1 else ""
            pair = []
            for val, items in groups:
                if len(pair) + len(items) > 2:
                    break
                pair += sorted(items)
            result = choices[key]
            if winner != result[method + "_first"] or "|".join(pair) != result[method + "_list"]:
                raise ValueError("Leading choice or tied block differs")
    if seen != len(details) or len(choices) != len(features["queries"]):
        raise ValueError("Missing or duplicated results")
    return seen
