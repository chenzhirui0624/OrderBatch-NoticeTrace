"""Run the packaged library on the archived inputs without modifying either original.

The version-level file checks target the exact zlib environment of the measurements.
Use CPython 3.12 with assertions, C++17, zlib, Node.js, Git and the time-zone tools.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from zipfile import ZipFile

ARCHIVE = "NoticeTrace-SPE-R5-offline.zip"
EXPECTED = "fb730fbe1736221941a8ea865c679c6a238f290b291567eeb644ed0b17b24cc7"


def install_copy(repo, source):
    """Replace only the implementation in a private, disposable comparison tree."""
    target = source / "OrderBatch"
    for name in ("orderbatch", "tests", "native"):
        for file in (repo / name).iterdir():
            if file.suffix in {".py", ".hpp", ".cpp"}:
                shutil.copyfile(file, target / name / file.name)
    (target / "native/read_member.py").write_text(
        "from orderbatch.reader import lines\n", encoding="utf-8"
    )
    (source / "Prices/price_map.py").write_text(
        "from orderbatch.pricing import Choice, PriceMap, prices, keep_counts\n",
        encoding="utf-8",
    )


def compare_writer(work, source):
    from shared import read_csv
    from writer import SOURCES, build, dataset, inspect

    expected = read_csv(source / "Solver-audit/results/paired.csv")
    rows = {
        (v["project"], int(v["slack"]), v["solver"], v["version"]): v for v in expected
    }
    assert len(rows) == len(expected) == 560
    program = build(work)
    checked = 0
    for project in SOURCES:
        history = dataset(source / "Native-fixtures", project)
        names = []
        for k, (_, raw) in enumerate(history):
            path = work / f"{project}-{k}.txt"
            path.write_bytes(raw)
            names.append(str(path))
        for slack in (2, 32):
            for choice in ("range", "sparse"):
                for probe in (False, True):
                    mode = choice + ("_probe" if probe else "")
                    out = work / f"{project}-{slack}-{mode}"
                    options = ["--solver", choice]
                    if not probe:
                        options.append("--no-probe")
                    args = [
                        str(program),
                        *options,
                        "volume",
                        "16384",
                        "4",
                        str(slack),
                        str(out),
                        *names,
                    ]
                    result = subprocess.run(
                        args, check=True, capture_output=True, timeout=240, text=True
                    )
                    actual = list(csv.DictReader(io.StringIO(result.stdout)))
                    for i, ((version, raw), line) in enumerate(
                        zip(history, actual, strict=True)
                    ):
                        key = (project, slack, mode, version)
                        target = rows.pop(key)
                        for k, v in line.items():
                            if not k.endswith("_ns"):
                                assert v == target[k], (key, k, v, target[k])
                        cuts = tuple(map(int, target["ends"].split(".")))
                        check = inspect(
                            out / str(i),
                            raw,
                            (cuts, int(target["calls"]), int(target["volume"])),
                            line,
                            True,
                        )
                        for k, v in check.items():
                            assert str(v) == target[k], (key, k)
                        checked += 1
            print(
                project,
                slack,
                len(history),
                "versions × four modes matched",
                flush=True,
            )
    assert checked == 560 and not rows
    print(
        "560 file/index pairs, all member decodes and 1,680 line-range reads passed.",
        flush=True,
    )


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    here = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", nargs="?", type=Path, default=here / ARCHIVE)
    parser.add_argument("--repo", type=Path, default=here.parent / "GitHub/OrderBatch")
    parser.add_argument("--node", default="node")
    parser.add_argument("--writer-only", action="store_true")
    args = parser.parse_args()
    if hashlib.sha256(args.archive.read_bytes()).hexdigest() != EXPECTED:
        raise ValueError("Supply the unmodified offline data archive")
    with TemporaryDirectory(prefix="orderbatch-compare-") as dirname:
        work = Path(dirname).resolve()
        with ZipFile(args.archive) as z:
            assert z.testzip() is None
            z.extractall(work)
        root = work / "NoticeTrace-SPE-R5"
        install_copy(args.repo.resolve(), root)
        app = root / "OrderBatch"
        sys.path.insert(0, str(app))
        import orderbatch
        import verify

        assert Path(orderbatch.__file__).resolve().is_relative_to(app)
        assert orderbatch.__version__ == "0.1.1"
        print("Test target", orderbatch.__version__, flush=True)
        compare_writer(work, root)
        if args.writer_only:
            return
        env = dict(os.environ, PYTHONPATH=str(app), PYTHONDONTWRITEBYTECODE="1")
        subprocess.run(
            [sys.executable, "-B", "verify.py", "--full"],
            cwd=root / "Prices",
            env=env,
            check=True,
        )
        # The archived price driver imports its own examples.py.
        # Add the example package only for the source-distribution tests.
        for path in (args.repo / "examples").glob("*.py"):
            shutil.copyfile(path, app / "examples" / path.name)
        folder = work / "regenerate"
        folder.mkdir()
        # The archived inventory describes 0.1.0. Only use its reconstruction
        # routine for the replacement, after verifying the outer archive above.
        options = SimpleNamespace(
            archive=root / verify.OLD,
            fixtures=root / "Native-fixtures",
            old_tables=False,
            strict_native=True,
            node=args.node,
        )
        verify.full(options, folder)
        print("All comparisons with the recorded outcomes passed. No timings replaced.")


if __name__ == "__main__":
    main()
