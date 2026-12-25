"""Build a small indexed gzip sequence in a new folder, verify and read selected lines."""

import argparse
import gzip
import shutil
import subprocess
import tempfile
from pathlib import Path

from orderbatch.reader import lines

root = Path(__file__).resolve().parents[1]


def main(dest):
    data = [
        b"alpha\nbeta\ngamma\ndelta\nomega\n",
        b"alpha\nbeta\nupdate\ngamma\ndelta\nomega\n",
        b"alpha\nbeta\nupdate\ngamma\ndelta\nomega\n",
    ]
    compiler = shutil.which("clang++") or shutil.which("g++")
    if not compiler:
        raise SystemExit("A C++17 compiler and zlib headers are needed.")
    with tempfile.TemporaryDirectory(prefix="ordergz-demo-") as tmp:
        p = Path(tmp)
        paths = []
        for i, body in enumerate(data):
            path = p / (str(i) + ".txt")
            path.write_bytes(body)
            paths.append(str(path))
        exe = p / "ordergz"
        subprocess.run(
            [
                compiler,
                "-std=c++17",
                "-O3",
                str(root / "native/ordergz.cpp"),
                "-lz",
                "-o",
                str(exe),
            ],
            check=True,
        )
        subprocess.run([str(exe), "volume", "12", "4", "2", str(dest), *paths], check=True)
        for i, body in enumerate(data):
            assert gzip.decompress((dest / f"{i}.gz").read_bytes()) == body
        chosen = lines(dest / "1.gz", 1, 4)
        assert chosen == b"beta\nupdate\ngamma\n"
        print("Extracted lines [1,4) from 1.gz")
        print(chosen.decode("ascii"), end="")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path, help="new directory, parent must exist")
    main(parser.parse_args().output)
