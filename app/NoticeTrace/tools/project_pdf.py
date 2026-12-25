"""Project first-page DOI positions from local, trusted PDFs using pypdf and Poppler."""

import argparse
import csv
import io
import json
import subprocess
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET

from noticetrace.collect import doi
from noticetrace.pdf_links import compare, printed, resolver


def empty(name, document, flag):
    return dict(file=name, document_doi=document, status=flag, words=[], actions=[])


def geometry(raw, name, document, poppler):
    import pypdf

    pdf = pypdf.PdfReader(io.BytesIO(raw))
    page = pdf.pages[0]
    base = empty(name, document, "unsupported")
    base.update(pages=len(pdf.pages), sha256=sha256(raw).hexdigest())
    box = page.mediabox
    if (
        page.rotation
        or float(page.get("/UserUnit", 1)) != 1
        or float(box.left) != 0
        or float(box.bottom) != 0
    ):
        return base
    out = subprocess.run(
        [poppler, "-bbox", "-f", "1", "-l", "1", "-enc", "UTF-8", "-", "-"],
        input=raw,
        capture_output=True,
        check=True,
        timeout=55,
    )
    first = ET.fromstring(out.stdout).find(".//{*}page")
    if first is None:
        return base
    width, height = float(first.get("width")), float(first.get("height"))
    if abs(width - float(box.width)) > 0.05 or abs(height - float(box.height)) > 0.05:
        return base
    base.update(width=width, height=height, status="read")
    for w in first.iterfind(".//{*}word"):
        key = printed(w.text or "")
        if key:
            xy = [float(w.get(k)) for k in ("xMin", "yMin", "xMax", "yMax")]
            if xy[0] < xy[2] and xy[1] < xy[3]:
                base["words"].append(dict(doi=key, box=xy))
    for item in page.get("/Annots", []):
        link = item.get_object()
        if link.get("/Subtype") != "/Link" or not link.get("/A"):
            continue
        action = link["/A"]
        key = resolver(action.get("/URI", "")) if action.get("/S") == "/URI" else ""
        if not key:
            continue
        a, b, c, d = map(float, link["/Rect"])
        if a != c and b != d:
            rect = [min(a, c), height - max(b, d), max(a, c), height - min(b, d)]
            base["actions"].append(dict(doi=key, box=[round(n, 6) for n in rect]))
    return base


def project(raw, name, document, poppler):
    from pypdf.errors import PyPdfError

    try:
        return geometry(raw, name, document, poppler)
    except (
        ET.ParseError,
        PyPdfError,
        ValueError,
        IndexError,
        KeyError,
        TypeError,
        AttributeError,
        subprocess.SubprocessError,
    ) as error:
        print(name, type(error).__name__, flush=True)
        return dict(
            empty(name, document, "failed"),
            error=type(error).__name__,
            sha256=sha256(raw).hexdigest(),
        )


def build(docs, poppler):
    import pypdf

    version = (
        subprocess.run([poppler, "-v"], capture_output=True, check=True)
        .stderr.decode()
        .splitlines()[0]
    )
    result = dict(
        schema="noticetrace.pdf.1", pypdf=pypdf.__version__, poppler=version, documents=docs
    )
    compare(result)
    return result


def load(manifest, poppler):
    rows = []
    with manifest.open(encoding="utf-8-sig", newline="") as f:
        source = csv.DictReader(f)
        if not source.fieldnames or not {"file", "document_doi"} <= set(source.fieldnames):
            raise ValueError("Use columns file,document_doi")
        for row in source:
            name, n = row["file"] or "", doi(row["document_doi"])
            if not n or Path(name).name != name or not name.lower().endswith(".pdf"):
                raise ValueError("Use a plain PDF filename and a document DOI")
            file = manifest.parent / name
            if not file.is_file():
                rows.append(empty(name, n, "unavailable"))
            else:
                rows.append(project(file.read_bytes(), name, n, poppler))
    return build(rows, poppler)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("--pdftotext", default="pdftotext")
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    data = load(args.manifest, args.pdftotext)
    with args.out.open("x", encoding="utf8") as f:
        json.dump(data, f, ensure_ascii=False, sort_keys=True, indent=2)
        f.write("\n")
