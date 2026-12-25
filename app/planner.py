"""Small offline front end to the unmodified OrderBatch Python API."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "OrderBatch"))
import orderbatch as ob


def integer(value, name, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{name} 应为 {low} 到 {high} 之间的整数。")
    return value


def token(value):
    return (
        isinstance(value, str)
        and 0 < len(value) <= 80
        and value == value.strip()
        and value.isprintable()
    )


def solve(data):
    """Use positive or zero fresh costs, exact free matches and a fixed cache."""
    if not isinstance(data, dict):
        raise ValueError("输入必须是 JSON 对象。")
    fields = {"keys", "weights", "cached", "count", "setup", "slack"}
    if data.keys() - fields:
        raise ValueError(
            "含未知字段。允许 keys、weights、cached、count、setup、slack。"
        )
    keys = data.get("keys")
    if (
        not isinstance(keys, list)
        or not 1 <= len(keys) <= 160
        or not all(map(token, keys))
    ):
        raise ValueError(
            "请提供 1 到 160 个非空记录标识，每个最多 80 个字符，首尾无空格。"
        )
    n = len(keys)
    w = data.get("weights", [1] * n)
    if not isinstance(w, list) or len(w) != n:
        raise ValueError(f"记录有 {n} 条，请按相同顺序提供 {n} 个权重。")
    for j, value in enumerate(w):
        integer(value, f"第 {j + 1} 个权重", 0, 10**9)
    groups = data.get("cached", [])
    if not isinstance(groups, list) or len(groups) > 160:
        raise ValueError("缓存必须是最多 160 个组的列表。")
    for j, g in enumerate(groups):
        if not isinstance(g, list) or not 1 <= len(g) <= 160 or not all(map(token, g)):
            raise ValueError(f"缓存第 {j + 1} 行应为非空记录组，每组至多 160 条。")
    count = integer(data.get("count", 3), "每组上限", 1, 160)
    setup = integer(data.get("setup", 1), "新建组固定成本", 0, 10**9)
    slack = integer(data.get("slack", 0), "额外组数", 0, 16)
    # Do not enable reuse when the same label describes two representations.
    seen = {}
    for key, wt in zip(keys, w, strict=True):
        if seen.setdefault(key, wt) != wt:
            raise ValueError("同名记录的权重须一致。不同版本请使用不同标识。")
    reach = ob.limits(w, count=count)
    hits = ob.occurrences(keys, reach, [tuple(g) for g in groups])
    problem = ob.prepare(reach, hits, weights=w, setup=setup)
    usable = {(a, b): extra for a, b, extra in ob.requirements(problem)}

    def detail(ends):
        cost = ob.evaluate(problem, ends)
        rows = []
        left = 0
        for right in ends:
            saved = (left, right) in usable
            rows.append(
                {
                    "start": left,
                    "end": right,
                    "keys": keys[left:right],
                    "cached": saved,
                    "cost": 0 if saved else sum(w[left:right]) + setup,
                }
            )
            left = right
        if cost != sum(r["cost"] for r in rows):
            raise ArithmeticError("分组成本核对失败。")
        return {
            "cost": cost,
            "ends": list(ends),
            "groups": rows,
            "reused": sum(r["cached"] for r in rows),
        }

    best = ob.plan(problem, slack=slack, method="sparse")
    dense = ob.plan(problem, slack=slack, method="dense")
    baseline = detail(ob.greedy(reach))
    chosen = detail(best.ends)
    if (best.ends, best.cost) != (dense.ends, dense.cost) or chosen[
        "cost"
    ] != best.cost:
        raise ArithmeticError("求解器结果不一致。")
    if (
        chosen["cost"] > baseline["cost"]
        or len(best.ends) > problem.distance[0] + slack
    ):
        raise ArithmeticError("分组方案没有通过预算校验。")
    selected = {(g["start"], g["end"]) for g in chosen["groups"] if g["cached"]}
    offers = [
        {
            "start": a,
            "end": b,
            "minimum_slack": need,
            "credit": setup + sum(w[a:b]),
            "chosen": (a, b) in selected,
        }
        for (a, b), need in sorted(usable.items())
    ]
    return {
        "version": ob.__version__,
        "input": {
            "keys": keys,
            "weights": w,
            "cached": groups,
            "count": count,
            "setup": setup,
            "slack": slack,
        },
        "minimum_groups": problem.distance[0],
        "group_limit": min(n, problem.distance[0] + slack),
        "baseline": baseline,
        "plan": chosen,
        "savings": baseline["cost"] - chosen["cost"],
        "offers": offers,
        "checked": True,
    }


def sample(name):
    if name not in {"overlap", "threshold", "repeated"}:
        raise ValueError("未知示例")
    return json.loads((ROOT / "samples" / (name + ".json")).read_text(encoding="utf8"))
