"""Reconstruct the four main tables and quantitative abstract from the study files.

This read-only check uses Python 3.10+ and the standard library. The full
archived test run is needed to repeat the underlying enumerations.
"""

from __future__ import annotations

import argparse
import csv
import io
import re
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import accumulate
from pathlib import Path
from statistics import median
from xml.etree import ElementTree as ET
from zipfile import ZipFile

R5 = "NoticeTrace-SPE-R5/"
R4 = "NoticeTrace-R4/NoticeTrace-R2/R2/verification/results/"
EXPECTED = "fb730fbe1736221941a8ea865c679c6a238f290b291567eeb644ed0b17b24cc7"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def read_csv(archive, path):
    with archive.open(path) as f:
        yield from csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig"))


def manuscript(docx):
    with ZipFile(docx) as zipped:
        body = ET.fromstring(zipped.read("word/document.xml")).find(W + "body")

    def text(element):
        return "".join(t.text or "" for t in element.iter(W + "t")).strip()

    tables = []
    for table in body.findall(W + "tbl"):
        cells = [
            [text(cell) for cell in row.findall(W + "tc")]
            for row in table.findall(W + "tr")
        ]
        tables.append(cells[2 if len(tables) == 1 else 1 :])
    assert len(tables) == 4
    paragraphs = [text(p) for p in body.findall(W + "p")]
    (results,) = (p for p in paragraphs if p.startswith("Results."))
    return tables, results


def enumerations(archive):
    """Counts come from completed runs. The producers abort on any wrong cut."""
    for name, label in (
        ("unit", "Unit"),
        ("volume", "Volume"),
        ("prices", "Priced"),
        ("bands", "Bands"),
    ):
        entries = list(read_csv(archive, R5 + f"OrderBatch/results/small_{name}.csv"))
        assert [int(r["n"]) for r in entries] == list(range(8 if name == "unit" else 6))
        yield [
            label,
            *(
                f"{sum(int(r[k]) for r in entries):,}" if k in entries[0] else "–"
                for k in ("decisions", "overlap", "old_cap_wrong", "ablation_changes")
            ),
            "0",
        ]


def lists(archive):
    """Join each measurement to its recorded cuts before summing a round."""
    methods = ("range", "chain", "switch", "range-all", "switch-all")
    cases = {}
    totals = defaultdict(int)
    decisions = Counter()
    seen = set()
    with ZipFile(
        io.BytesIO(archive.read(R5 + "NoticeTrace-SPE-R4-replication-candidate.zip"))
    ) as earlier:
        for i, r in enumerate(read_csv(earlier, R4 + "multi.csv")):
            if r["mode"] != "own":
                continue
            ends = list(accumulate(map(int, r["cuts"].split("."))))
            assert ends[-1] == int(r["keys"])
            cases[i] = r, sha256(".".join(map(str, ends)).encode()).hexdigest()[:20]
            decisions[r["depth"], "All"] += 1
            if r["overlap"] == "1":
                decisions[r["depth"], "Overlapping"] += 1
        for record in read_csv(earlier, R4 + "history_times.csv"):
            i = int(record["row"])
            expected, digest = cases[i]
            assert all(
                expected[k] == record[k]
                for k in ("service", "source", "depth", "step", "matches", "overlap")
            )
            assert digest == record["ends"]
            rep, method = int(record["rep"]), record["method"]
            assert 1 <= rep <= 11 and method in methods and (i, rep, method) not in seen
            seen.add((i, rep, method))
            value = int(record["ns"])
            assert value > 0
            totals[record["depth"], "All", method, rep] += value
            if record["overlap"] == "1":
                totals[record["depth"], "Overlapping", method, rep] += value
    assert len(seen) == len(cases) * 11 * 5 == 55110
    for label, depths in [("All", ("1", "4", "16")), ("Overlapping", ("4", "16"))]:
        for depth in depths:
            values = [
                median(totals[depth, label, m, j] for j in range(1, 12)) / 1e6
                for m in methods
            ]
            yield [
                depth,
                label,
                str(decisions[depth, label]),
                *(f"{v:,.1f}" for v in values),
            ]


def builds(archive):
    files = defaultdict(dict)
    for r in read_csv(archive, R5 + "Solver-audit/results/paired.csv"):
        key = r["project"], int(r["slack"]), r["version"]
        assert r["solver"] not in files[key]
        files[key][r["solver"]] = tuple(
            r[k]
            for k in ("input_sha256", "end_sha256", "output_sha256", "index_sha256")
        )
    modes = {"range", "sparse", "range_probe", "sparse_probe"}
    assert len(files) == 140
    assert all(set(v) == modes and len(set(v.values())) == 1 for v in files.values())
    times = defaultdict(dict)
    for row in read_csv(archive, R5 + "Solver-audit/results/rounds.csv"):
        key = row["project"], int(row["slack"]), row["solver"]
        j = int(row["rep"])
        assert j not in times[key]
        times[key][j] = int(row["solver_ns"]), int(row["wall_ns"])
    assert len(times) == 24 and all(set(x) == set(range(1, 13)) for x in times.values())
    for project, label in [("tz", "tzdata"), ("mime", "mime-db"), ("ucd", "Unicode")]:
        both = [times[project, 2, m] for m in ("range_probe", "sparse_probe")]
        assert all(both[0][j][1] > both[1][j][1] for j in both[0])
        ns = [
            median(x[k] for x in records.values()) for k in (0, 1) for records in both
        ]
        yield [label, *(f"{t / 1e6:.2f}" for t in ns), f"{1 - ns[3] / ns[2]:.1%}"]


def releases(archive):
    rows = list(read_csv(archive, R5 + "OrderBatch/results/transfer.csv"))
    primary = [r for r in rows if r["primary"] == "1"]
    assert len(rows) == 3942 and len(primary) == 219
    for project, label in [
        ("flask", "Flask"),
        ("pytest", "pytest"),
        ("tz", "tzdata"),
        ("mime", "mime-db"),
    ]:
        series = [r for r in primary if r["project"] == project]
        assert all(r["depth"] == "4" and r["slack"] == "2" for r in series)
        delta = [int(r["own_volume"]) - int(r["count_volume"]) for r in series]
        outcomes = [
            sum(x < 0 for x in delta),
            delta.count(0),
            sum(x > 0 for x in delta),
        ]
        sums = [
            sum(int(r[k + "_volume"]) for r in series)
            for k in ("count", "fixed", "own")
        ]
        yield [
            label,
            str(len(series)),
            str(sum(int(r["count_overlap"]) for r in series)),
            *(f"{v / 1e6:.3f}" for v in sums),
            "/".join(map(str, outcomes)),
        ]


def traffic(archive):
    rows = [
        r
        for r in read_csv(archive, R5 + "Prices/results/ties.csv")
        if r["source"] in ("CR", "MED")
    ]
    assert len(rows) == 1002
    assert all(
        r["fixed_" + k] == r["count_" + k] for r in rows for k in ("calls", "groups")
    )

    def total(k):
        return sum(int(r[k]) for r in rows)

    fixed = total("count_bytes") - total("fixed_bytes")
    calls = total("own_calls") - total("count_calls")
    added = total("own_bytes") - total("count_bytes")
    return [
        f"{fixed:,}",
        f"{len(rows):,}",
        f"{calls:,}",
        f"{calls / total('count_calls'):.2%}",
        f"{added:,}",
        f"{added / total('count_bytes'):.2%}",
    ]


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--article",
        type=Path,
        default=root.parent / "投稿文件/01_NoticeTrace_SPE_R6.docx",
    )
    parser.add_argument(
        "--archive", type=Path, default=root / "NoticeTrace-SPE-R5-offline.zip"
    )
    args = parser.parse_args()
    assert sha256(args.archive.read_bytes()).hexdigest() == EXPECTED
    printed, abstract = manuscript(args.article)
    with ZipFile(args.archive) as archive:
        for n, generate in enumerate([enumerations, lists, builds, releases], 1):
            table = list(generate(archive))
            for i, (actual, expected) in enumerate(
                zip(printed[n - 1], table, strict=True), 1
            ):
                if actual != expected:
                    raise ValueError(
                        f"Table {n}, data row {i} has {actual}, expected {expected}"
                    )
            print(f"Table {n} matches {len(table)} reconstructed rows.")
        first = printed[0][0]
        changes = [float(v[-1][:-1]) for v in printed[2]]
        values = [
            first[1],
            first[4],
            first[2],
            f"{min(changes):.1f}%",
            f"{max(changes):.1f}%",
            *traffic(archive),
        ]
        printed_values = re.findall(r"\d+(?:,\d{3})*(?:\.\d+)?%?", abstract)
        if printed_values != values:
            raise ValueError(f"Abstract gives {printed_values}, expected {values}")
        print("Abstract results include the checked values", *values)
    print(
        "Table 1 zeros rely on checked runs. Use the archived full test to repeat enumeration."
    )


if __name__ == "__main__":
    main()
