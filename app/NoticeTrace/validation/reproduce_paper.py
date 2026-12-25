"""Rebuild the display inputs from the source distribution, using Python 3.9+.
All numeric study inputs, optional evidence views and a provenance manifest are local.
"""

import argparse
import json
import os
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "paper"
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=str(ROOT / "src"))


def run(*commands):
    subprocess.run(
        [sys.executable, *map(str, commands)],
        cwd=ROOT,
        check=True,
        env=ENV,
        stdout=subprocess.DEVNULL,
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True, help="New output directory")
    args = p.parse_args()
    out = args.out.resolve()
    if out.exists():
        p.error("Use an unused output path")
    out.mkdir(parents=True)
    dest = out / "tables"
    run(PAPER / "study_data.py", ROOT, dest)
    run("validation/status_check.py", "--out", out / "supplement")
    run("validation/mentions_check.py", "--out", out / "supplement")
    run("validation/prompt_check.py", "--out", out / "supplement")
    run("validation/passage_check.py", "--out", out / "supplement")
    run("validation/section_check.py", "--out", out / "supplement")
    run("validation/primer_check.py", "--out", out / "supplement")
    run("validation/value_check.py")
    for program, result in [("sql_check", "limits"), ("visual_check", "visual")]:
        run("validation/" + program + ".py", "--rows", out / "supplement" / (result + ".csv"))
    observed = {
        f.relative_to(out).as_posix(): sha256(f.read_bytes()).hexdigest()
        for f in sorted(out.rglob("*"))
        if f.is_file()
    }
    expected = json.loads((PAPER / "expected.json").read_text(encoding="utf-8"))
    if observed != expected:
        bad = [
            k for k in sorted(set(observed) | set(expected)) if observed.get(k) != expected.get(k)
        ]
        raise ValueError("Differences in " + ", ".join(bad))
    print("Checked study inputs and auxiliary comparisons:", len(observed), "files")
    run(
        "-m",
        "noticetrace",
        "audit",
        "examples/status_frame/known.json",
        "--out",
        out / "status_extension",
    )
    run(
        "-m",
        "noticetrace",
        "mentions",
        "examples/mentions/coded.csv",
        "--snapshot",
        "examples/mentions/lookup.json",
        "--out",
        out / "mentions",
    )
    run("validation/passage_views.py", "--out", out)
    target = out / "label_view.html"
    run(
        PAPER / "label_view.py",
        out / "supplement/status_extension.csv",
        target,
        "--english",
        "--home",
        "status_extension/report.html",
    )
    for filename, language in [("editorial.html", ["--english"]), ("editorial_zh.html", [])]:
        run(
            PAPER / "prompt_view.py",
            out / "supplement/prompt_pairs.csv",
            out / "supplement/prompt_methods.csv",
            out / filename,
            *language,
        )
    (out / "SHA256SUMS.txt").write_bytes(
        "".join(
            sha256(f.read_bytes()).hexdigest() + "  " + f.relative_to(out).as_posix() + "\n"
            for f in sorted(out.rglob("*"))
            if f.is_file()
        ).encode("utf-8")
    )
    print(
        "Open",
        out / "excerpts.html",
        out / "sections.html",
        out / "primers.html",
        target,
        out / "editorial.html",
        "and",
        out / "mentions/coverage.html",
    )
    print("This check reuses saved metadata, titles, captures and prior judgements.")


if __name__ == "__main__":
    main()
