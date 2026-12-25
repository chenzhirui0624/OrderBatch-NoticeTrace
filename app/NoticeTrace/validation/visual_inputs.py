"""Optional read-only measurements from the two figure leads.

Use the given source files and original resolution. No image is written.
See docs/visual-check.md for file names and recorded versions.
"""

import argparse
import csv
import io
import json
import math
import re
from collections import Counter
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

BASE = Path(__file__).resolve().parents[1] / "examples"
INPUT = BASE / "visual"
DEFS = json.loads((INPUT / "receipts.json").read_text(encoding="utf-8"))


def need(condition, message):
    if not condition:
        raise ValueError(message)


def checked(folder, key):
    path = folder / (key + ".raw")
    need(
        sha256(path.read_bytes()).hexdigest() == DEFS[key]["sha256"],
        key + " file differs from the recorded version",
    )
    return path


def picture(folder, key):
    import numpy as np
    from PIL import Image

    with Image.open(checked(folder, key)) as img:
        need(img.mode == "RGB" and img.format == "JPEG", "Expected an RGB JPEG")
        rgb = np.asarray(img)
        need(rgb.shape[1] % 3 == 0, "Three equal panels")
        return rgb


def measures(rgb, panel, n):
    """Native pixels assigned by centre coordinates. No interpolation or image output."""
    import numpy as np

    h, w = rgb.shape[0], rgb.shape[1] // 3
    x = (2 * np.arange(w) + 1) * n // (2 * w)
    y = (2 * np.arange(h) + 1) * n // (2 * h)
    group = (x[None, :] + n * y[:, None]).ravel()
    raw = rgb[:, panel * w : (panel + 1) * w, :]
    darkness = (765 - raw.astype("int32").sum(axis=2)).ravel()
    return (np.bincount(group, weights=darkness) / (3 * np.bincount(group))).tolist()


def sums(a, b):
    pairs = list(zip(a, b))
    return [
        len(a),
        math.fsum(a),
        math.fsum(b),
        math.fsum(t * t for t in a),
        math.fsum(t * t for t in b),
        math.fsum(i * j for i, j in pairs),
    ]


def panels(folder):
    images = {k: picture(folder, "G017" + k) for k in ("news", "now", "change")}
    out = []
    for j, p in enumerate(["height", "SLA", "LeafN"]):
        for n in (6, 12, 24, 48):
            a = measures(images["news"], j, n)
            for key in ("now", "change"):
                b = measures(images[key], j, n)
                out.append(dict(panel=p, divisions=n, record=key, sums=sums(a, b)))
    return out


def maps(folder):
    records = {}
    with ZipFile(checked(folder, "G117data")) as z:
        previous = None
        for k in ("A", "B"):
            name = "source_data/figure_5" + k + ".csv"
            content = z.read(name)
            fields = csv.DictReader(
                io.TextIOWrapper(io.BytesIO(content), encoding="utf-8-sig", newline="")
            )
            cells = set()
            tot = Counter()
            for row in fields:
                x, y = int(row["x"]), int(row["y"])
                need((x, y) not in cells, "Repeated cell")
                cells.add((x, y))
                tot[row["cause"].strip()] += 1
            need(not previous or previous == cells, "Map coverage differs")
            previous = cells
            records[k] = dict(
                counts=dict(tot), coordinates=len(cells), sha256=sha256(content).hexdigest()
            )
    return records


def src_captions(folder):
    from lxml import etree, html

    def data_csv(p):
        with (BASE / p).open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))

    ledger = {r["page_id"]: r for r in data_csv("digest/manifest.csv")}
    obs = {
        r["page_id"]: r
        for r in json.loads((BASE / "digest/observations.json").read_text(encoding="utf-8"))[
            "pages"
        ]
    }
    res = {}
    for k, fid in [("G017", "Fig2"), ("G117", "Fig5")]:
        xml = etree.parse(
            str(checked(folder, k + "article")),
            etree.XMLParser(no_network=True, resolve_entities=False),
        )
        fig = xml.find('.//fig[@id="' + fid + '"]')
        need(fig is not None, "Missing figure")
        raw = (folder / ledger[k]["file"]).read_bytes()
        need(sha256(raw).hexdigest() == obs[k]["sha256"], "Different digest")
        doc = html.fromstring(raw.decode("utf-8"))
        captions = [
            e
            for e in doc.xpath("//article//figcaption")
            if DEFS[k + "news"]["url"] in e.getparent().xpath(".//img/@src")
        ]
        need(len(captions) == 1, "Caption uniqueness")
        expected = xml.xpath('//article-id[@pub-id-type="doi"]/text()')[0]
        text = " ".join("".join(captions[0].itertext()).split())
        need(expected in text, "Unexpected credit")
        res[k] = dict(figure=fid, doi=expected, news_sha256=obs[k]["sha256"])
        if k == "G117":
            for key, ss in [
                ("news_caption", text),
                ("article_caption", " ".join("".join(fig.itertext()).split())),
            ]:
                m = re.search(
                    r"urban cover[^.]{0,160}broadleaf forest[^.]{0,100}?(\d+)% and (\d+)%", ss
                )
                need(m is not None, "Caption check")
                res[k][key] = dict(urban=int(m[1]), broadleaf=int(m[2]))
    return res


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    for name in DEFS:
        checked(args.folder, name)
    result = dict(
        panels=panels(args.folder), map=maps(args.folder), captions=src_captions(args.folder)
    )
    with args.out.open("x", encoding="utf-8") as f:
        json.dump(result, f, sort_keys=True, indent=2, ensure_ascii=False)
        f.write("\n")
    print("Wrote the aggregate measurements.")
