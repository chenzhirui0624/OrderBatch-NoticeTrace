"""Rebuild the per-title counts and link labels from saved PLOS XML.

Requires lxml only for this optional reconstruction. Inspect source licences
before any later collection. Keep original manuscripts in the local cache.
"""

import argparse
import json
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from lxml import etree as ET
from mentions_input import require
from passage_input import encoded
from primer_collect import SEARCH, address

from noticetrace.collect import doi
from noticetrace.documents import citation_map, extract_jats
from noticetrace.locate import project, rank

EX = Path(__file__).resolve().parents[1] / "examples/primers"
HREF = "{http://www.w3.org/1999/xlink}href"


def cache_file(folder, receipt):
    require(receipt["status"] == 200, "Unavailable response")
    f = folder / (sha256(receipt["url"].encode()).hexdigest() + ".raw")
    data = f.read_bytes()
    require(sha256(data).hexdigest() == receipt["sha256"], "Unexpected response bytes")
    return data


def stage(roster, cache, folder):
    require(roster["query"]["url"] == SEARCH, "Wrong frame")
    meta = json.loads(cache_file(cache, roster["query"]))["response"]
    require(len(roster["pages"]) == meta["numFound"] == len(meta["docs"]), "Incomplete index")
    folder.mkdir(exist_ok=False)
    for i, (source, record) in enumerate(zip(roster["pages"], meta["docs"]), 1):
        code = source["story_id"]
        require(
            source["receipt"]["url"] == address(record["id"])
            and record["id"] == source["document_doi"]
            and code == f"J{i:03}",
            "Unexpected source identity",
        )
        raw = cache_file(cache, source["receipt"])
        require(b"creativecommons.org/licenses/by/" in raw, "Check source license")
        (folder / (code + ".xml")).write_bytes(raw)


def reference_ids(ref):
    typed = ref.xpath('.//*[@pub-id-type="doi" or @ext-link-type="doi"]/text()')
    linked = ref.xpath(
        ".//ext-link/@xlink:href", namespaces={"xlink": "http://www.w3.org/1999/xlink"}
    )
    candidates = {doi(v) for v in [*typed, *linked]} - {""}
    return next(iter(candidates)) if len(candidates) == 1 else ""


def inspect(path, record):
    tree = ET.parse(
        str(path), ET.XMLParser(resolve_entities=False, no_network=True, load_dtd=False)
    )
    require(
        tree.xpath('string(/article/front/article-meta/article-id[@pub-id-type="doi"])').lower()
        == record["document_doi"],
        "Wrong source DOI",
    )
    require(
        "Primer" in tree.xpath("/article/front/article-meta/article-categories//subject/text()"),
        "Unexpected genre",
    )
    license_uri = tree.find("front/article-meta/permissions/license").get(HREF)
    require(
        license_uri.split("://")[-1].startswith("creativecommons.org/licenses/by/"), "Check licence"
    )
    creator = tree.findtext("front/article-meta/permissions/copyright-holder")
    heading = " ".join(
        tree.xpath("string(/article/front/article-meta/title-group/article-title)").split()
    )
    biblio = {}
    titles = defaultdict(set)
    refs = tree.xpath("/article/back/ref-list//ref")
    for ref in refs:
        key = ref.attrib["id"]
        require(key not in biblio, "Duplicate reference identifier")
        target = reference_ids(ref)
        biblio[key] = target
        if target:
            titles[target].update(
                " ".join(t.xpath("string(.)").split()) for t in ref.xpath(".//article-title")
            )
    queries = {k: next(iter(v)) if len(v) == 1 else "" for k, v in titles.items()}
    # Separate XPath for all narrative paragraphs. Strip markers but preserve every tail.
    blocks = tree.xpath("/article/body//p[not(ancestor::*[ancestor::body and not(self::sec)])]")
    pool = {}
    links = Counter()
    targets = defaultdict(set)
    for i, p in enumerate(blocks, 1):
        pid = f"P{i:04}"
        marks = p.xpath(
            './/xref[@ref-type="bibr"][not(ancestor::fig or ancestor::table-wrap or ancestor::boxed-text or ancestor::fn or ancestor::supplementary-material)]'
        )
        ids = [x for m in marks for x in m.get("rid", "").split()]
        links["markers"] += len(marks)
        links["explicit_ids"] += len(ids)
        for x in p.xpath(
            ".//*[self::xref or self::fig or self::table-wrap or self::boxed-text or self::fn or self::supplementary-material]"
        ):
            x.tail = " " + (x.tail or "")
        ET.strip_elements(
            p,
            "xref",
            "fig",
            "table-wrap",
            "boxed-text",
            "fn",
            "supplementary-material",
            with_tail=False,
        )
        text = " ".join(p.xpath("string(.)").split())
        if text:
            pool[pid] = text
        for rid in ids:
            if rid not in biblio:
                links["missing_rid"] += 1
            elif not biblio[rid]:
                links["no_doi"] += 1
            elif not text:
                links["empty_text"] += 1
            else:
                targets[biblio[rid]].add(pid)
                links["mapped"] += 1
    label = dict(
        story_id=record["story_id"],
        document_doi=record["document_doi"],
        title=heading,
        license=license_uri,
        credit=creator,
        paragraphs=len(blocks),
        references=len(refs),
        missing_ids=sum(not v for v in biblio.values()),
        citation_links=dict(links),
        assigned={k: sorted(targets[k]) for k in queries},
    )
    return queries, pool, label


def build(cache, roster, folder):
    stage(roster, cache, folder)
    features, local, sources = extract_jats(folder)
    # Score first. Only the second pass reads identifying links.
    predicted = rank(features)
    print(
        "Pre-assignment ranking SHA256",
        sha256(json.dumps(predicted, sort_keys=True).encode()).hexdigest(),
        flush=True,
    )
    items, paragraphs, links = [], [], []
    for page in roster["pages"]:
        s = page["story_id"]
        q, p, rec = inspect(folder / (s + ".xml"), page)
        require(local[s] == p, "Different text extraction: " + s)
        items.extend((s, a, t) for a, t in q.items())
        paragraphs.extend((s, k, t) for k, t in p.items())
        links.append(rec)
    require(features == project(items, paragraphs)[0], "Different paragraph or title features")
    explicit, counts = citation_map(folder, sources)
    truth = {
        (doc["story_id"], doi, p)
        for doc in links
        for doi, positions in doc["assigned"].items()
        for p in positions
    }
    observed = {(r["story_id"], r["article_doi"], r["passage_id"]) for r in explicit}
    checks = sum((Counter(doc["citation_links"]) for doc in links), Counter())
    require(
        observed == truth and len(explicit) == len(truth) and counts == dict(checks),
        "Independent citation maps differ",
    )
    print("Distinct paragraph–reference links:", len(observed), dict(checks))
    return {"counts.json": features, "documents.json": sources, "targets.json": links}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--roster", type=Path, default=EX / "roster.json")
    p.add_argument("--cache", type=Path, required=True)
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    with TemporaryDirectory() as tmp:
        files = build(
            args.cache, json.loads(args.roster.read_text(encoding="utf-8")), Path(tmp) / "documents"
        )
    if args.out:
        args.out.mkdir(exist_ok=False)
    for name, info in files.items():
        raw = encoded(info)
        if args.out:
            (args.out / name).write_bytes(raw)
        else:
            require(raw == (EX / name).read_bytes(), "Projection changed: " + name)
        print(name, sha256(raw).hexdigest())
