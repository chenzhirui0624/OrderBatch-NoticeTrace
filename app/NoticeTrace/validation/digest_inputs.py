"""Project public HTML or independently re-check the digests against a local cache."""

import sys
import tempfile
from datetime import date
from hashlib import sha256
from pathlib import Path

from digest_collect import OUT, load, save
from verify_v4 import require, table, write

from noticetrace.intake import intake, project


def manifest():
    book = load(OUT / "frame.json")
    log = load(OUT / "ledger.json")
    require(
        len(log) == len(book["selected"])
        and all(x["id"] == f"G{i:03}" for i, x in enumerate(log, 1)),
        "Digest roster differs",
    )
    for x, u in zip(log, book["selected"]):
        r = x["receipts"][-1]
        require(u == r["url"] and all(m["url"] == u for m in x["receipts"]), "Digest mismatch")
        name = sha256(u.encode()).hexdigest() + ".raw"
        when = date.fromisoformat(u.split("press/")[1][:10].replace("/", "-")).isoformat()
        yield dict(page_id=x["id"], outlet="Muser Press", published=when, item_url=u, file=name)


def paths(root):
    log = load(OUT / "ledger.json")
    for m, x in zip(manifest(), log):
        rs = x["receipts"]
        loc = root / ("retry" + str(len(rs) - 1)) if len(rs) > 1 else root
        if rs[-1]["status"] == 200:
            source = loc / m["file"]
            require(
                sha256(source.read_bytes()).hexdigest() == rs[-1]["sha256"], "File digest changed"
            )
            yield m, source
        else:
            yield m, None


def project_pages(root):
    roster = list(manifest())
    manifest_file = OUT / "manifest.csv"
    if not manifest_file.exists():
        write(manifest_file, roster)
    require(table(manifest_file) == roster, "Different manifest")
    with tempfile.TemporaryDirectory() as tmp:
        for r, path in paths(root):
            if path:
                target = Path(tmp) / r["file"]
                target.write_bytes(path.read_bytes())
        d = project(manifest_file, tmp, "post-content", True)
    f = OUT / "observations.json"
    if not f.exists():
        save(f, d)
    require(load(f) == d, "HTML projection changed")
    pages, items, links, totals = intake(d)
    origins = OUT / "origins.txt"
    ids = sorted({r["article_doi"] for r in items})
    if not origins.exists():
        origins.write_text("".join(a + "\n" for a in ids), encoding="utf-8")
    require(ids == origins.read_text().splitlines(), "Different input DOI set")
    print(totals)


if __name__ == "__main__":
    project_pages(Path(sys.argv[1]).resolve())
