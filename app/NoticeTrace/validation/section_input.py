"""Optional offline HTML projection for the section test (requires lxml).

Use only byte-identical digest inputs you can legitimately keep. The saved
projection contains counts and hashes, never the text of the news stories.
"""

import argparse
import re
from hashlib import sha256
from pathlib import Path

from digest_collect import load
from digest_inputs import paths
from mentions_input import require
from passage_input import encoded

from noticetrace.locate import project
from noticetrace.pdf_links import resolver

EX = Path(__file__).resolve().parents[1] / "examples"
FOLDER = EX / "sections"


def text_of(elem, mask=False):
    query = ".//text()[not(ancestor::script or ancestor::style or ancestor::template or ancestor::noscript)"
    if mask:
        query += " and not(ancestor::a)"
    return " ".join(" ".join(elem.xpath(query + "]")).split())


def hash_text(seq):
    return sha256(" ".join(" ".join(seq).split()).encode()).hexdigest()


def read_page(content):
    from lxml import html

    tree = html.fromstring(content.decode("utf-8-sig"), parser=html.HTMLParser(no_network=True))
    root = tree.xpath(
        "//article//div[contains(concat(' ',normalize-space(@class),' '),' post-content ')]"
    )
    require(len(root) == 1, "Check article scope")
    parts = []
    positions = []
    links = []
    for el in root[0].iterdescendants():
        if el.tag in ("h2", "h3", "h4", "h5") and "wp-block-heading" in el.get("class", "").split():
            parts.append(dict(masked=[], full=[text_of(el)], removed=0))
        elif el.tag == "a":
            a = resolver(el.get("href", "").strip())
            if a:
                links.append(a)
                positions.append(len(parts))
        elif parts and el.tag == "p":
            text = text_of(el)
            part = parts[-1]
            part["full"].append(text)
            if (
                any(resolver(t.strip()) for t in el.xpath(".//a/@href"))
                or re.search(r"10\.\d{4,9}/", text)
                or re.match(r"journal\s+reference", text, re.I)
            ):
                part["removed"] += 1
            else:
                part["masked"].append(text_of(el, True))
    verify = [
        dict(
            masked=hash_text(p["masked"]),
            full=hash_text(p["full"]),
            removed=p["removed"],
            kept=len(p["masked"]),
        )
        for p in parts
    ]
    return links, positions, parts, verify


def build(cache, titles):
    index = load(EX / "digest/observations.json")
    pages = {r["page_id"]: r for r in index["pages"]}
    origin = set((EX / "digest/origins.txt").read_text(encoding="utf-8").splitlines())
    roster = []
    queries = []
    pools = {"masked": [], "full": []}
    require(set(titles) == origin, "Title DOI set differs")
    for m, path in paths(cache):
        key = m["page_id"]
        original = pages[key]
        require(path is not None, "Unavailable page")
        links, positions, parts, verify = read_page(path.read_bytes())
        require(links == original["links"], "DOI order differs on " + key)
        roster.append(
            dict(story_id=key, source_sha256=original["sha256"], positions=positions, blocks=verify)
        )
        if not links or not parts:
            continue
        for a in sorted(set(links)):
            queries.append((key, a, titles[a]["title"]))
        for i, block in enumerate(parts, 1):
            for field in pools:
                txt = " ".join(block[field]).strip() or "—"
                pools[field].append((key, f"B{i:02}", txt))
    return {
        "blocks.json": roster,
        **{f"{k}.json": project(queries, v)[0] for k, v in pools.items()},
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cache", type=Path)
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    titles = load(FOLDER / "titles.json")["articles"]
    files = build(args.cache, titles)
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
    for name, v in files.items():
        data = encoded(v)
        if args.out:
            (args.out / name).write_bytes(data)
        else:
            require(data == (FOLDER / name).read_bytes(), "Projection differs in " + name)
        print(name, len(data), sha256(data).hexdigest())
