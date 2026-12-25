"""Log conflicts between declared correction links and selected English genre labels."""

import re
from pathlib import Path
from xml.etree import ElementTree as ET

from .collect import doi
from .jats import HREF, inspect
from .leads import PREFIX, normalize

FIELDS = (
    "file",
    "document_doi",
    "document_type",
    "title",
    "subjects",
    "relation_types",
    "related_dois",
    "typed_pairs",
    "flag",
)
OTHER = re.compile(
    r"^(?:(?:general )?commentary|editorial|letter to the editor|retraction|expression of concern|comment on)\b"
)


def examine(raw):
    check, pairs = inspect(raw)
    output = dict.fromkeys(FIELDS[1:], "")
    output["typed_pairs"] = str(len(pairs))
    if check["status"] in {"unreadable", "unsupported_entity_declaration"}:
        return {**output, "flag": "unreadable"}
    doc = ET.fromstring(raw)
    meta = doc.find("front/article-meta")
    if doc.tag != "article" or meta is None:
        return {**output, "flag": "outside_profile"}
    ids = [doi(s.text) for s in meta.findall("article-id[@pub-id-type='doi']")]
    title = ""
    el = meta.find("title-group/article-title")
    if el is not None:
        title = " ".join("".join(el.itertext()).split())
    subjects = [
        " ".join("".join(el.itertext()).split())
        for el in meta.findall("article-categories/subj-group/subject")
    ]
    tags = meta.findall("related-article")
    types = [e.get("related-article-type", "") for e in tags]
    targets = [doi(e.get(HREF)) for e in tags]
    genre = doc.get("article-type", "")
    labels = [normalize(s) for s in [title, *subjects]]
    marker = any(PREFIX.match(s) for s in labels)
    explicit = any(OTHER.match(s) for s in labels)
    typed = genre == "correction" or "corrected-article" in types
    if typed and explicit:
        flag = "other_genre"
    elif marker and not pairs:
        flag = "label_without_typed_pair"
    elif typed and not pairs:
        flag = "incomplete_pair"
    elif pairs and not any(labels):
        flag = "no_label"
    else:
        flag = "no_rule_trigger"
    return dict(
        document_doi=ids[0] if len(ids) == 1 else "",
        document_type=genre,
        title=title,
        subjects=" | ".join(subjects),
        relation_types=" | ".join(types),
        related_dois=" | ".join(targets),
        typed_pairs=str(len(pairs)),
        flag=flag,
    )


def ledger(folder, log):
    return [dict(file=r["file"], **examine((Path(folder) / r["file"]).read_bytes())) for r in log]
