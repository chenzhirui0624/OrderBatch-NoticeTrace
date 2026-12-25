"""Local input adapters for locating article titles in complete documents.

The reader passes the scorer a bag of cited titles and a separate paragraph
stream. Bibliographic cross-reference positions are never part of the projection.
"""

import json
import re
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET

from .collect import doi
from .jats import HREF
from .locate import KEY, identifier, project, source_rows
from .phrases import Paragraphs


def _file(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("Expected a regular local document: " + path.name)
    data = path.read_bytes()
    data.decode("utf-8-sig")
    return data


class Reader(Paragraphs):
    """Keep the original case when the user opts to read the passage."""

    def finish(self):
        if self.block:
            self.pars.append(" ".join("".join(self.block[0]).split()))
        self.block = None


def extract_articles(queries, folder, region=""):
    if re.search(r"\s", region):
        raise ValueError("Use a single CSS class token for --region")
    items = list(source_rows(queries, (*KEY, "title")))
    passages, sources = [], []
    stories = sorted({identifier(q[0]) for q in items})
    if len(set(s.casefold() for s in stories)) != len(stories):
        raise ValueError("Use distinct document IDs ignoring case")
    for story in stories:
        data = _file(Path(folder) / (story + ".html"))
        reader = Reader(region)
        reader.feed(data.decode("utf-8-sig"))
        reader.close()
        reader.finish()
        if reader.info["articles"] != 1 or (region and reader.info["regions"] != 1):
            raise ValueError("Expected one article and one selected region: " + story)
        count = add_paragraphs(story, reader.pars, passages)
        sources.append(
            dict(
                story_id=story,
                sha256=sha256(data).hexdigest(),
                kind="html",
                region=region,
                paragraphs=len(reader.pars),
                retained=count,
            )
        )
    return (*project(items, passages), sources)


def add_paragraphs(story, texts, passages):
    rows = [(story, f"P{i:04}", text) for i, text in enumerate(texts, 1) if text]
    if not rows:
        raise ValueError("No nonempty narrative paragraphs: " + story)
    passages.extend(rows)
    return len(rows)


def _body(node):
    for child in node:
        if child.tag == "p":
            yield child
        elif child.tag == "sec":
            yield from _body(child)


OMIT = {"fig", "table-wrap", "boxed-text", "fn", "supplementary-material"}


def _words(node):
    yield node.text or ""
    for x in node:
        if x.tag != "xref" and x.tag not in OMIT:
            yield from _words(x)
        else:
            yield " "
        yield x.tail or ""


def _reference(ref):
    keys = set()
    for node in ref.iter():
        if node.tag in {"object-id", "pub-id"} and node.get("pub-id-type") == "doi":
            keys.add(doi(node.text))
        if node.tag == "ext-link":
            keys.add(doi(node.get(HREF)))
            if node.get("ext-link-type") == "doi":
                keys.add(doi(node.text))
    keys.discard("")
    titles = {" ".join("".join(t.itertext()).split()) for t in ref.iter("article-title")}
    return keys, titles - {""}


def _article(data):
    """Single unqualified JATS article. Use explicit DOI fields and links only."""
    text = data.decode("utf-8-sig")
    if "<!ENTITY" in text.upper() or "\x00" in text:
        raise ValueError("Use UTF-8 XML without entity declarations")
    try:
        article = ET.fromstring(text)
    except ET.ParseError as exc:
        raise ValueError("Invalid JATS XML") from exc
    if article.tag != "article" or len(article.findall("body")) != 1:
        raise ValueError("Expected one JATS article and body without a default namespace")
    return article


def read_jats(data):
    article = _article(data)
    paragraphs = [" ".join("".join(_words(node)).split()) for node in _body(article.find("body"))]
    refs = article.findall("back/ref-list//ref")
    entries = defaultdict(set)
    counts = dict(references=len(refs), no_doi=0, conflicting_dois=0, usable_references=0)
    for ref in refs:
        ids, titles = _reference(ref)
        if not ids:
            counts["no_doi"] += 1
        elif len(ids) > 1:
            counts["conflicting_dois"] += 1
        else:
            counts["usable_references"] += 1
            entries[next(iter(ids))].update(titles)
    titles = {k: next(iter(t)) if len(t) == 1 else "" for k, t in entries.items()}
    counts.update(
        queries=len(titles),
        missing_titles=sum(not t for t in entries.values()),
        conflicting_titles=sum(len(t) > 1 for t in entries.values()),
    )
    return paragraphs, titles, counts


def extract_jats(folder):
    docs = sorted(Path(folder).glob("*.xml"))
    if not docs:
        raise ValueError("Supply a directory with JATS .xml files")
    if len({p.stem.casefold() for p in docs}) != len(docs):
        raise ValueError("Use distinct document IDs ignoring case")
    items, passages, sources = [], [], []
    for doc in docs:
        story = identifier(doc.stem)
        data = _file(doc)
        paragraphs, titles, counts = read_jats(data)
        if not titles:
            raise ValueError("No explicit unambiguous DOI in the reference list: " + story)
        count = add_paragraphs(story, paragraphs, passages)
        sources.append(
            dict(
                story_id=story,
                sha256=sha256(data).hexdigest(),
                kind="jats",
                paragraphs=len(paragraphs),
                retained=count,
                **counts,
            )
        )
        items.extend((story, a, t) for a, t in titles.items())
    return (*project(items, passages), sources)


CITATIONS = ("item_id", "article_doi", "locator", "story_id", "passage_id")


def _markers(node):
    """Citations in figure, table, box and footnote content are out of scope."""
    for child in node:
        if child.tag == "xref":
            if child.get("ref-type") == "bibr":
                yield child.get("rid", "").split()
        elif child.tag not in OMIT:
            yield from _markers(child)


def citation_map(folder, sources):
    """Read explicit JATS positions separately, after rankings have been produced.

    A duplicate reference ID, even with the same text, does not provide an
    unambiguous target. Never expand a citation range from its printed label.
    """
    links = set()
    counts = Counter()
    for source in sources:
        s = identifier(source["story_id"])
        raw = _file(Path(folder) / (s + ".xml"))
        if sha256(raw).hexdigest() != source["sha256"]:
            raise ValueError("JATS file changed between scoring and citation lookup: " + s)
        article = _article(raw)
        refs = defaultdict(list)
        for ref in article.findall("back/ref-list//ref"):
            if ref.get("id"):
                refs[ref.get("id")].append(_reference(ref)[0])
        for i, p in enumerate(_body(article.find("body")), 1):
            clean = "".join(_words(p)).strip()
            for ids in _markers(p):
                counts["markers"] += 1
                counts["explicit_ids"] += len(ids)
                if not ids:
                    counts["no_rid"] += 1
                for rid in ids:
                    candidates = refs.get(rid)
                    if not candidates:
                        counts["missing_rid"] += 1
                    elif len(candidates) != 1 or len(candidates[0]) > 1:
                        counts["ambiguous"] += 1
                    elif not candidates[0]:
                        counts["no_doi"] += 1
                    elif not clean:
                        counts["empty_text"] += 1
                    else:
                        counts["mapped"] += 1
                        links.add((s, next(iter(candidates[0])), f"P{i:04}"))
    rows = [
        dict(item_id=f"J{i:06}", article_doi=a, locator=f"{s} / {p}", story_id=s, passage_id=p)
        for i, (s, a, p) in enumerate(sorted(links), 1)
    ]
    return rows, dict(counts)


def attach_citations(report, positions):
    """Show citation evidence without selecting passages on the user's behalf."""
    mapping = defaultdict(list)
    for row in positions:
        mapping[(row["story_id"], row["article_doi"])].append(row["passage_id"])
    report["native_jats"] = True
    for row in report["rows"]:
        row["cited"] = mapping[(row["story_id"], row["article_doi"])]
    report["identity"] = sha256(json.dumps(report, sort_keys=True).encode()).hexdigest()
