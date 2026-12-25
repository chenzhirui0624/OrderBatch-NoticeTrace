"""Plot the fixed-cache and separate-history contrasts from Prices/results/ties.csv."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from statistics import median

import matplotlib as mpl

mpl.use("Agg")
from matplotlib import pyplot as plt

INK = "#162838"
BLUE = "#124D91"
RUST = "#A43916"
LOW = "#05665F"
TICK = "#465B6A"
RULE = "#ABBDCA"


def aggregate(filename):
    with filename.open(encoding="utf-8-sig", newline="") as data:
        rows = [r for r in csv.DictReader(data) if r["series"] != "release"]
    out = []
    for service in ("CR", "MED"):
        for series, n in (("News", 53), ("Calendar", 24), ("Transfer", 90)):
            for depth in (1, 4, 16):
                path = [
                    r
                    for r in rows
                    if (r["source"], r["series"], int(r["depth"]))
                    == (service, series, depth)
                ]
                if [int(r["version"]) for r in path] != list(range(n)):
                    raise ValueError((service, series, depth, len(path)))

                def change(mode, field, path=path):
                    return sum(
                        int(r[mode + "_" + field]) - int(r["count_" + field])
                        for r in path
                    )

                if any(
                    r["count_" + k] != r["fixed_" + k]
                    for r in path
                    for k in ("calls", "groups")
                ):
                    raise ValueError("Count objectives changed on a fixed input")
                out.append(
                    (
                        service,
                        series,
                        depth,
                        change("fixed", "bytes"),
                        change("own", "bytes"),
                        change("own", "calls"),
                    )
                )
    if len(rows) != 1002:
        raise ValueError("Unexpected number of bibliographic rows")
    return out


def draw(values, folder):
    folder.mkdir(exist_ok=True, parents=True)
    mpl.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 8.6,
            "ps.fonttype": 42,
            "svg.fonttype": "path",
            "svg.hashsalt": "orderbatch-paths",
            "savefig.facecolor": "white",
        }
    )
    fig = plt.figure(figsize=(6.5, 350 / 72))
    ax = fig.add_axes((0, 0, 1, 1))
    ax.axis("off")
    ax.set(xlim=(0, 468), ylim=(350, 0))

    def label(x, y, s, align="center", color=INK, size=8.1, weight="normal"):
        ax.text(
            x, y, s, ha=align, va="center", fontsize=size, color=color, weight=weight
        )

    def line(x1, y1, x2, y2, color=RULE, width=0.48, order=1, dash="-"):
        ax.plot(
            [x1, x2],
            [y1, y2],
            lw=width,
            color=color,
            ls=dash,
            zorder=order,
            solid_capstyle="butt",
        )

    def signed(q):
        return (f"{q:+d}" if q else "0").replace("-", "−")

    def pos_bytes(q):
        return 182 + q * 0.00119

    def pos_calls(q):
        return 331 + q * 0.74

    label(200, 10, "(a)  Change in target bytes (kB)", weight="bold", size=9.4)
    label(377, 10, "(b)  Change in calls", weight="bold", size=9.4)
    label(4, 31, "Service", "left", weight="bold")
    label(49, 31, "Input", "left", weight="bold")
    label(101, 31, "W", weight="bold")
    line(3, 41, 465, 41, TICK, 0.7)
    line(3, 320, 465, 320, TICK, 0.7)
    for x in (-40, 0, 40, 80):
        where = pos_bytes(1000 * x)
        label(where, 31, signed(x), color=TICK)
        line(
            where,
            41,
            where,
            320,
            RULE if x else TICK,
            0.42 if x else 0.75,
            dash=":" if x else "-",
        )
    for x in (-20, 0, 40, 80, 120):
        where = pos_calls(x)
        label(where, 31, signed(x), color=TICK)
        line(
            where,
            41,
            where,
            320,
            RULE if x else TICK,
            0.42 if x else 0.75,
            dash=":" if x else "-",
        )

    for i, (service, series, depth, fixed, own, calls) in enumerate(values):
        y = 50 + i * 15.35
        color = RUST if own > 0 else LOW
        if i % 9 == 0:
            label(4, y, service, "left", weight="bold")
        if i % 3 == 0:
            label(49, y, series, "left")
            if i:
                line(
                    3 if i == 9 else 49,
                    y - 7.7,
                    465,
                    y - 7.7,
                    TICK if i == 9 else RULE,
                    0.72 if i == 9 else 0.40,
                )
        label(106, y, str(depth), "right")
        line(pos_bytes(fixed), y - 1.95, pos_bytes(own), y + 1.95, TICK, 0.8)
        ax.plot(
            pos_bytes(fixed),
            y - 1.95,
            marker="o",
            color=BLUE,
            ms=4.3,
            mew=0.95,
            mfc="white",
        )
        ax.plot(pos_bytes(own), y + 1.95, marker="s", color=color, ms=3.65, mew=0.5)
        bar = RUST if calls > 0 else LOW if calls < 0 else TICK
        line(pos_calls(0), y, pos_calls(calls), y, bar, 1.85, 2)
        ax.plot(pos_calls(calls), y, marker="o", color=bar, ms=2.65, mew=0.4)
        label(463, y, signed(calls), "right", bar, size=8.1)
    for x, symbol, edge, fill, text in [
        (18, "o", BLUE, "white", "Fixed Count cache"),
        (142, "s", LOW, LOW, "Replay, decrease"),
        (261, "s", RUST, RUST, "Replay, increase"),
    ]:
        ax.plot(x, 336, marker=symbol, ms=4.5, mew=0.85, color=edge, mfc=fill)
        label(x + 8, 336, text, "left", size=8.2)
    label(460, 336, "1 kB = 1,000 bytes", "right", color=TICK, size=7.9)
    name = folder / "Figure_5"
    fig.savefig(name.with_suffix(".png"), dpi=375)
    fig.savefig(
        name.with_suffix(".tiff"), dpi=800, pil_kwargs={"compression": "tiff_lzw"}
    )
    for suffix in (".eps", ".svg"):
        fig.savefig(
            name.with_suffix(suffix),
            metadata={"Date": None} if suffix == ".svg" else {},
        )
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ties", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    values = aggregate(args.ties)
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / "paths.csv").open("w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(
            (
                "service",
                "input",
                "depth",
                "fixed_bytes_change",
                "own_bytes_change",
                "own_calls_change",
            )
        )
        writer.writerows(values)
    print(
        "Totals",
        [sum(v[k] for v in values) for k in (3, 4, 5)],
        "median byte change",
        median(v[4] for v in values),
    )
    draw(values, args.output)
