"""Optional PDF projection. Stores DOI indicators only. No full pages are distributed."""

import argparse
import io
import re
import subprocess
import unicodedata
from pathlib import Path

from frontiers_collect import get_file
from pathways_input import GROUPS, OUT, dump, relations
from repeat_check import verify as repeated
from verify_v4 import assessment, read, require

CASES = ("F005", "F006", "F007", "R068", "R089", "D057", "D060", "D069")
FILE = OUT / "pdf.json"


def probes():
    result = []
    for group in GROUPS:
        extra = {}
        for r in relations(group):
            extra.setdefault(r["file"][:-4], set()).update(r["object_dois"].split(" | "))
        for row in repeated()[1] if group == "repeated" else assessment(group):
            key = row["id"]
            if group != "repeated" and key not in CASES:
                continue
            names = extra.get(key, set())
            for field in ["html_button", "typed_targets", "med_articles"]:
                names.update(row.get(field, "").split("|"))
            n = row["doi"]
            names = sorted(names - {"", n})
            result.append(
                dict(frame=group, id=key, doi=n, journal=row["journal"], candidates=names)
            )
    require(
        len(result) == 74 and {r["id"] for r in result if r["frame"] != "repeated"} == set(CASES),
        "Different study",
    )
    return result


def hits(raw, keys):
    val = "".join(unicodedata.normalize("NFKC", raw).casefold().split())
    return sorted(n for n in keys if re.search(re.escape(n) + r"(?![0-9])", val))


def measure(raw, keys, poppler):
    import pypdf

    pdf = pypdf.PdfReader(io.BytesIO(raw))
    first = pdf.pages[0]
    targets = []
    for field in first.get("/Annots", []):
        a = field.get_object().get("/A")
        if a:
            targets.append(str(a.get_object().get("/URI", "")))
    p = subprocess.run(
        [poppler, "-f", "1", "-l", "1", "-enc", "UTF-8", "-", "-"],
        input=raw,
        capture_output=True,
        check=True,
    )
    text = first.extract_text()
    revised = text
    for i, k in enumerate("zero one two three four five six seven eight nine".split()):
        revised = revised.replace("/" + k + ".tnum", str(i))
    return dict(
        pages=len(pdf.pages),
        pypdf=hits(text, keys),
        glyph_test=hits(revised, keys),
        poppler=hits(p.stdout.decode("utf8"), keys),
        uri=sorted({s for target in targets for s in hits(target, keys)}),
    )


def run(cache, poppler):
    import fontTools
    import pypdf

    cache.mkdir(parents=True, exist_ok=True)
    rows = []
    for r in probes():
        s, raw = get_file(r["doi"], "pdf", cache, r["journal"])
        earlier = []
        if s["status"] in (0, 408, 429, 500, 502, 503, 504):
            earlier.append(s)
            second = cache / "retry1"
            second.mkdir(exist_ok=True)
            s, raw = get_file(r["doi"], "pdf", second, r["journal"])
        entry = dict(r, receipt=s, previous=earlier)
        keys = [r["doi"], *r["candidates"]]
        if s["status"] == 200 and raw.startswith(b"%PDF-"):
            entry.update(measure(raw, keys, poppler))
        rows.append(entry)
        print(
            r["id"],
            s["status"],
            entry.get("pages"),
            entry.get("pypdf"),
            entry.get("poppler"),
            flush=True,
        )
    return dict(
        pypdf=pypdf.__version__,
        fonttools=fontTools.__version__,
        poppler=subprocess.run([poppler, "-v"], capture_output=True, check=True)
        .stderr.decode()
        .splitlines()[0],
        rows=rows,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("cache", type=Path)
    p.add_argument("--pdftotext", default="pdftotext")
    a = p.parse_args()
    data = run(a.cache, a.pdftotext)
    if not FILE.exists():
        dump(FILE, data)
    else:
        require(data == read(FILE), "PDF observations changed")
