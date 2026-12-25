"""Offline engineering check. Evaluate two ways of applying the same title rule."""

import csv
import gc
import hashlib
import json
import platform
import statistics
import sys
import time
import tracemalloc
from pathlib import Path
from tempfile import TemporaryDirectory

from noticetrace import __version__
from noticetrace.leads import PREFIX, catalogue, screen

ROOT = Path(__file__).resolve().parents[1]


def nested(path):
    # Use the same CSV reader, Unicode normalization and label recognizer.
    # This reference finds candidates by scanning the originals for each prefixed title.
    records = []
    probes = []
    for journal, k, y, _, t in catalogue(path):
        if not t:
            continue
        m = PREFIX.match(t)
        if m:
            probes.append((journal, k, y, t[m.end() :]))
        else:
            records.append((journal, k, y, t))
    output = []
    for journal, k, y, t in probes:
        matches = [(s, year) for j, s, year, title in records if j == journal and title == t]
        eligible = [s for s, year in matches if year <= y]
        label = (
            "generic"
            if not t
            else "short"
            if len(t.split()) < 5
            else "absent"
            if not matches
            else "later"
            if not eligible
            else "collision"
            if len(eligible) > 1
            else "lead"
        )
        output.append((k, label, eligible[0] if label == "lead" else ""))
    return sorted(output)


def indexed(path):
    return sorted(
        (r["notice_doi"], r["status"], r["possible_article_doi"]) for r in screen(path)[0]
    )


def run(path, repeats):
    files = {}
    for tag, func in [("nested", nested), ("indexed", indexed)]:
        vals = func(path)
        files[tag] = dict(wall_ms=[], profile=None)
        if tag == "nested":
            expected = vals
        if vals != expected:
            raise RuntimeError("Different decisions")
    for i in range(repeats):
        methods = [("nested", nested), ("indexed", indexed)]
        if i % 2:
            methods.reverse()
        for name, fn in methods:
            gc.collect()
            t = time.perf_counter_ns()
            answer = fn(path)
            delta = time.perf_counter_ns() - t
            if answer != expected:
                raise RuntimeError("Mismatch")
            files[name]["wall_ms"].append(round(delta / 1e6, 4))
    for name, fn in methods:
        times = files[name]["wall_ms"]
        gc.collect()
        tracemalloc.start()
        answer = fn(path)
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        if answer != expected:
            raise RuntimeError("Mismatch in memory run")
        q = statistics.quantiles(times, n=4, method="inclusive")
        files[name]["profile"] = dict(
            median_ms=statistics.median(times),
            lo_ms=q[0],
            hi_ms=q[-1],
            min_ms=min(times),
            max_ms=max(times),
            peak_python_bytes=peak,
        )
    return dict(
        methods=files,
        queries=len(expected),
        proposals=sum(bool(k) for _, __, k in expected),
        digest=hashlib.sha256(json.dumps(expected).encode()).hexdigest(),
    )


def benchmark():
    with (ROOT / "examples/titles/catalogue.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = sorted(
            csv.DictReader(f), key=lambda r: hashlib.sha256(r["doi"].lower().encode()).hexdigest()
        )
    runs = []
    with TemporaryDirectory() as tmp:
        p = Path(tmp) / "sample.csv"
        for n in [1000, 2500, 5000, 7500, 10000, len(rows)]:
            with p.open("w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
                w.writeheader()
                w.writerows(rows[:n])
            obs = run(p, 12)
            runs.append(dict(n=n, **obs))
            print(
                n,
                obs["queries"],
                obs["proposals"],
                [(k, d["profile"]) for k, d in obs["methods"].items()],
                flush=True,
            )
    return dict(
        version=__version__,
        python=platform.python_version(),
        system=platform.system(),
        version_os=platform.mac_ver()[0] or platform.release(),
        architecture=platform.machine(),
        warmups=1,
        order="alternating, reference first in the first round",
        rounds=12,
        runs=runs,
    )


if __name__ == "__main__":
    obs = benchmark()
    with Path(sys.argv[1]).open("x", encoding="utf-8") as f:
        json.dump(obs, f, indent=2, sort_keys=True)
        f.write("\n")
