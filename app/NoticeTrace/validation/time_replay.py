"""Time complete offline audit commands on a local filesystem, including process startup."""

import argparse
import json
import platform
import statistics
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def time_command(count):
    checks = []
    with TemporaryDirectory() as t:
        for i in range(1 + count):
            out = Path(t) / str(i)
            cmd = [
                sys.executable,
                "-m",
                "noticetrace",
                "audit",
                str(ROOT / "examples/calendar2024.json"),
                "--out",
                str(out),
            ]
            start = time.perf_counter()
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
            seconds = time.perf_counter() - start
            data = json.loads((out / "summary.json").read_text(encoding="utf-8"))
            if data["n_pairs"] != 846 or data["counts"]["pair_class"].get("both") != 749:
                raise ValueError("Different output")
            if i:
                checks.append(seconds)
    return dict(
        tool="noticetrace audit",
        sample="calendar2024",
        system=platform.system(),
        system_version=platform.mac_ver()[0] or platform.release(),
        architecture=platform.machine(),
        python=platform.python_version(),
        version=data["version"],
        warmups=1,
        seconds=checks,
        median_seconds=statistics.median(checks),
        min_seconds=min(checks),
        max_seconds=max(checks),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--runs", default=7, type=int)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    if a.runs < 1:
        p.error("Expected at least one run")
    with a.out.open("x", encoding="utf-8") as f:
        json.dump(time_command(a.runs), f, indent=2)
        f.write("\n")
