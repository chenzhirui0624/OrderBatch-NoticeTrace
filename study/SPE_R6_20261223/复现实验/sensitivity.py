"""Recreate the two sensitivity tables from archived wall clocks and batch counts."""

from __future__ import annotations

import argparse
import csv
from collections import Counter, defaultdict
from io import TextIOWrapper
from itertools import product
from pathlib import Path
from statistics import median
from zipfile import ZipFile


def read(data, member):
    with data.open("NoticeTrace-SPE-R5/" + member) as stream:
        return list(csv.DictReader(TextIOWrapper(stream, encoding="utf-8-sig")))


def emit(out, name, rows):
    with (out / name).open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def timings(records):
    """Compare medians within each study cell and remove one paired round at a time."""
    wall = {}
    order = defaultdict(Counter)
    for row in records:
        tag = row["project"], int(row["slack"]), row["solver"]
        key = (*tag, int(row["rep"]))
        assert key not in wall
        wall[key] = int(row["wall_ns"])
        assert wall[key] > 0
        order[tag][int(row["position"])] += 1
    assert len(wall) == 288
    assert all(v == Counter({i: 3 for i in range(1, 5)}) for v in order.values())
    for (project, label), s, probe in product(
        [("tz", "tzdata"), ("mime", "mime-db"), ("ucd", "Unicode")],
        (2, 32),
        (False, True),
    ):
        suffix = "_probe" if probe else ""
        pairs = [
            (
                wall[project, s, "range" + suffix, i],
                wall[project, s, "sparse" + suffix, i],
            )
            for i in range(1, 13)
        ]

        def reduction(values):
            dense, sparse = zip(*values, strict=True)
            return 100 * (1 - median(sparse) / median(dense))

        savings = [100 * (1 - y / x) for x, y in pairs]
        dropped = [reduction(pairs[:i] + pairs[i + 1 :]) for i in range(len(pairs))]
        yield dict(
            history=label,
            slack=s,
            probe="On" if probe else "Off",
            wins=sum(saving > 0 for saving in savings),
            from_medians_pct=f"{reduction(pairs):.2f}",
            paired_median_pct=f"{median(savings):.2f}",
            smallest_pair_pct=f"{min(savings):.2f}",
            omit_low_pct=f"{min(dropped):.2f}",
            omit_high_pct=f"{max(dropped):.2f}",
        )


def histories(records):
    """Remove whole sets of paths. Every retained path keeps its original history."""
    rows = [r for r in records if r["source"] in {"CR", "MED"}]
    sizes = {"Calendar": 24, "News": 53, "Transfer": 90}
    paths = Counter((r["source"], r["series"], r["depth"]) for r in rows)
    assert (
        len(rows) == 1002
        and len(paths) == 18
        and all(n == sizes[k[1]] for k, n in paths.items())
    )
    assert all(
        r["count_calls"] == r["fixed_calls"]
        and r["count_groups"] == r["fixed_groups"]
        and int(r["fixed_bytes"]) <= int(r["count_bytes"])
        for r in rows
    )

    def totals(part, kind, omit):
        def total(k):
            return sum(int(r[k]) for r in part)

        calls = total("count_calls")
        volume = total("count_bytes")
        return dict(
            dimension=kind,
            omitted=omit,
            paths=len({(r["source"], r["series"], r["depth"]) for r in part}),
            states=len(part),
            fixed_bytes=total("fixed_bytes") - volume,
            base_calls=calls,
            call_change=total("own_calls") - calls,
            base_bytes=volume,
            byte_change=total("own_bytes") - volume,
        )

    full = totals(rows, "All", "None")
    assert (
        full["base_calls"],
        full["base_bytes"],
        full["fixed_bytes"],
        full["call_change"],
        full["byte_change"],
    ) == (45809, 44354699, -122363, 225, 103628)
    yield full
    for key, label in [
        ("source", "Service"),
        ("series", "Input"),
        ("depth", "History"),
    ]:
        for val in sorted({r[key] for r in rows}, key=(int if key == "depth" else str)):
            yield totals(
                [r for r in rows if r[key] != val],
                label,
                f"W = {val}" if key == "depth" else val,
            )


def main():
    if not __debug__:
        raise RuntimeError("Run with Python assertions enabled")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=Path)
    ap.add_argument("output", type=Path, help="New output directory")
    args = ap.parse_args()
    with ZipFile(args.archive) as data:
        timing = list(timings(read(data, "Solver-audit/results/rounds.csv")))
        paths = list(histories(read(data, "Prices/results/ties.csv")))
    assert len(timing) == 12 and len(paths) == 9
    args.output.mkdir(parents=True, exist_ok=False)
    emit(args.output, "round_sensitivity.csv", timing)
    emit(args.output, "path_sensitivity.csv", paths)
    print(
        f"Recovered {len(timing)} timing conditions and {len(paths)} path comparisons."
    )


if __name__ == "__main__":
    main()
