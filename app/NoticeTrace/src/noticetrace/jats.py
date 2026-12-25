"""Read explicit correction links in publisher JATS files, without network lookups."""

from datetime import date
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET

from .collect import doi

HREF = "{http://www.w3.org/1999/xlink}href"
FIELDS = ("article_doi", "notice_doi", "notice_date", "source_url", "event_date", "change_note")
LOG = ("file", "sha256", "status", "notice_doi", "targets", "unresolved_relations", "date_status")


def publication_date(meta):
    """Require complete digital publication dates. Do not impute a day from a month or year."""
    dates = set()
    for tag in meta.findall("pub-date"):
        if tag.get("pub-type") not in {"epub", "epub-ppub"} and not (
            tag.get("publication-format") == "electronic"
            and tag.get("date-type") in {None, "pub", "publication"}
        ):
            continue
        try:
            dates.add(
                date(*(int(tag.findtext(k, "")) for k in ("year", "month", "day"))).isoformat()
            )
        except (ValueError, TypeError):
            pass
    if len(dates) == 1:
        return dates.pop(), "exact"
    return "", "conflicting" if dates else "unknown"


def inspect(raw):
    """Narrow scope: one unqualified JATS article with direct article-meta relations."""
    row = dict(
        status="unreadable",
        sha256=sha256(raw).hexdigest(),
        notice_doi="",
        targets="0",
        unresolved_relations="0",
        date_status="unknown",
    )
    if b"<!ENTITY" in raw.upper():
        return {**row, "status": "unsupported_entity_declaration"}, []
    try:
        root = ET.fromstring(raw)
    except (ET.ParseError, LookupError, ValueError):
        return row, []
    meta = root.find("./front/article-meta")
    if root.tag != "article" or root.get("article-type") != "correction" or meta is None:
        return {**row, "status": "unsupported_document"}, []
    ids = [doi(x.text) for x in meta.findall("article-id[@pub-id-type='doi']")]
    if len(ids) != 1 or not ids[0]:
        return {**row, "status": "no_unique_notice_doi"}, []
    notice = ids[0]
    row["notice_doi"] = notice
    found = set()
    unresolved = 0
    for x in meta.findall("related-article[@related-article-type='corrected-article']"):
        article = doi(x.get(HREF))
        if article and article != notice:
            found.add(article)
        else:
            unresolved += 1
    day, state = publication_date(meta)
    status = (
        "partial" if found and unresolved else ("included" if found else "no_explicit_doi_target")
    )
    row.update(
        targets=str(len(found)),
        unresolved_relations=str(unresolved),
        date_status=state,
        status=status,
    )
    return row, [
        dict(
            article_doi=a,
            notice_doi=notice,
            notice_date=day,
            source_url="",
            event_date="",
            change_note="",
        )
        for a in sorted(found)
    ]


def extract_directory(path):
    files = sorted(p for p in Path(path).iterdir() if p.is_file() and p.suffix.lower() == ".xml")
    if not files:
        raise ValueError("Expected one or more local .xml files")
    log, records = [], {}
    for p in files:
        row, items = inspect(p.read_bytes())
        log.append({**row, "file": p.name})
        for r in items:
            key = r["article_doi"], r["notice_doi"]
            if key in records and records[key] != r:
                raise ValueError("Conflicting publisher dates for an identical pair")
            records[key] = r
    return log, [records[k] for k in sorted(records)]
