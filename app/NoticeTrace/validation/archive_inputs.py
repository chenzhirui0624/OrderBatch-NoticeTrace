"""Rebuild local inputs from dated public archive captures.

Raw pages are not bundled. Downloading is opt-in. Never save HTML in the
distribution directory. Each event time comes from the Internet Archive index.
"""

import argparse
import base64
import csv
import gzip
import json
import re
import time
from datetime import datetime
from hashlib import sha1, sha256
from pathlib import Path
from urllib.request import Request, urlopen

from noticetrace.history import COUNTS, INDEX, analyse

ARCHIVE = Path(__file__).resolve().parents[1] / "examples/archive"
URL = json.loads((ARCHIVE.parent / "news/observation.json").read_text(encoding="utf8"))["request"][
    "url"
]


def entries():
    raw = json.loads((ARCHIVE / "captures.json").read_text(encoding="utf8"))
    if raw[0] != ["timestamp", "digest", "statuscode", "original"]:
        raise ValueError("Unknown index columns")
    seen = set()
    for ts, d, status, url in sorted(raw[1:]):
        if url != URL or status != "200" or not re.fullmatch("[0-9]{14}", ts):
            raise ValueError("Outside selection")
        if d in seen:
            continue
        seen.add(d)
        yield ts, d, url


def fetch(cache, ts, u, download):
    p = cache / ("capture-" + ts)
    q = "https://web.archive.org/web/" + ts + "id_/" + u
    if not p.exists() and download:
        time.sleep(2.5)
        with urlopen(
            Request(q, headers={"User-Agent": "NoticeTrace/0.5.0 (archive comparison)"}), timeout=60
        ) as f:
            if f.status != 200 or f.geturl() != q:
                raise ValueError("Different archive capture")
            b = f.read()
        p.write_bytes(b)
    return q, p.read_bytes()


def csv_file(p, records, columns):
    with p.open("x", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=columns, lineterminator="\n")
        w.writeheader()
        w.writerows(records)


def prepare(folder, out, download=False):
    folder.mkdir(parents=True, exist_ok=True)
    html = folder / "decoded"
    html.mkdir(exist_ok=True)
    out.mkdir(exist_ok=True, parents=True)
    rows = []
    notes = []
    for i, (ts, digest, url) in enumerate(entries(), 1):
        q, b = fetch(folder, ts, url, download)
        if base64.b32encode(sha1(b).digest()).decode() != digest:
            raise ValueError("Archived bytes differ from the CDX digest at " + ts)
        decoded = gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b
        key = "H%02d" % i
        name = key + ".html"
        (html / name).write_bytes(decoded)
        dt = datetime.strptime(ts, "%Y%m%d%H%M%S").isoformat() + "Z"
        rows.append(
            dict(
                capture_id=key,
                captured_utc=dt,
                page_url=url,
                evidence_url="https://web.archive.org/web/" + ts + "/" + url,
                file=name,
                sha256=sha256(decoded).hexdigest(),
            )
        )
        notes.append(
            dict(
                capture_id=key,
                raw_url=q,
                cdx_digest=digest,
                original_size=len(b),
                html_size=len(decoded),
                raw_sha256=sha256(b).hexdigest(),
                html_sha256=rows[-1]["sha256"],
            )
        )
    csv_file(out / "manifest.csv", rows, INDEX)
    csv_file(out / "receipts.csv", notes, list(notes[0]))
    study = analyse(out / "manifest.csv", ARCHIVE / "probes.csv", html=html)
    csv_file(out / "counts.csv", study["counts"], COUNTS)
    print("Verified CDX payloads", len(rows), "observations", len(study["counts"]))
    print([r for r in study["transitions"] if r["transition"] != "unchanged"])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("cache", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--download", action="store_true")
    args = p.parse_args()
    prepare(args.cache, args.out, args.download)
