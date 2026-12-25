"""Optional post hoc check for a specific two-line Frontiers DOI layout."""

import argparse
import csv
import json
import re
import subprocess
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET

from noticetrace.pdf_links import printed


def parts(raw, doc, poppler):
    result = subprocess.run(
        [poppler, "-bbox", "-f", "1", "-l", "1", "-enc", "UTF-8", "-", "-"],
        input=raw,
        capture_output=True,
        check=True,
        timeout=55,
    )
    words = list(ET.fromstring(result.stdout).find(".//{*}page").iterfind(".//{*}word"))

    def coords(v):
        return [float(v.get(k)) for k in ("xMin", "yMin", "xMax", "yMax")]

    prefix = re.compile(r"10\.3389/[a-z]+\.", re.ASCII | re.I)
    tail = re.compile(r"([0-9]{4}\.[0-9]+)[.,]?")
    for w, n in zip(words, words[1:]):
        a, b = w.text or "", n.text or ""
        if not prefix.search(a) or not a.endswith(".") or not printed(a):
            continue
        m = tail.fullmatch(b)
        if not m:
            continue
        first = coords(w)
        ids = [
            i for i, x in enumerate(doc["words"], 1) if x["box"] == first and printed(a) == x["doi"]
        ]
        if len(ids) != 1:
            raise ValueError("Word location ambiguous")
        yield dict(
            file=doc["file"],
            sha256=doc["sha256"],
            word=ids[0],
            prefix=printed(a) + ".",
            continuation=m[1],
            box=coords(n),
        )


def prepare(data, files, executable):
    records = []
    for doc in data["documents"]:
        if doc["status"] != "read":
            continue
        raw = files[doc["file"]].read_bytes()
        if sha256(raw).hexdigest() != doc["sha256"]:
            raise ValueError("Different PDF")
        records.extend(parts(raw, doc, executable))
    return dict(schema="noticetrace.lines.1", files=len(data["documents"]), records=records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("projection", type=Path)
    parser.add_argument("--pdftotext", default="pdftotext")
    parser.add_argument("--out", type=Path, required=True)
    opts = parser.parse_args()
    with opts.manifest.open(encoding="utf-8-sig", newline="") as stream:
        files = {r["file"]: opts.manifest.parent / r["file"] for r in csv.DictReader(stream)}
    if not all(
        p.parent == opts.manifest.parent and p.suffix.lower() == ".pdf" for p in files.values()
    ):
        raise ValueError("Expected only local PDF filenames")
    output = prepare(json.loads(opts.projection.read_text(encoding="utf-8")), files, opts.pdftotext)
    with opts.out.open("x", encoding="utf-8") as stream:
        json.dump(output, stream, sort_keys=True, indent=2)
        stream.write("\n")
