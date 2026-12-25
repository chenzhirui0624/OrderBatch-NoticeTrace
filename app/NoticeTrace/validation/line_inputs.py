"""Rebuild the optional line-continuation observations from local PDFs."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples/pathways"
sys.path.insert(0, str(ROOT / "tools"))
from continuations import prepare  # noqa: E402


def documents(n):
    return json.loads((EX / f"geometry_{n}.json").read_text(encoding="utf-8"))


def filename(directory, d):
    retry = len(d["receipts"]) - 1
    folder = directory / f"retry{retry}" if retry else directory
    return folder / (d["document_doi"].split("/")[1] + ".pdf")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--pdftotext", default="pdftotext")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for n in (74, 334):
        data = documents(n)
        result = prepare(
            data,
            {d["file"]: filename(args.directory, d) for d in data["documents"]},
            args.pdftotext,
        )
        with (args.out / f"lines_{n}.json").open("x", encoding="utf-8") as out:
            json.dump(result, out, sort_keys=True, indent=2)
            out.write("\n")
        print(n, len(result["records"]))
        print([(i["file"], i["word"], i["prefix"] + i["continuation"]) for i in result["records"]])


if __name__ == "__main__":
    main()
