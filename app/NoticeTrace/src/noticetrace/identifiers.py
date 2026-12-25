"""Compare IDs within a single correction relation. Never modify strict DOI pairs."""

import re
from collections import defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET

from .collect import doi
from .evaluate import checked_routes
from .jats import HREF, inspect

FIELDS = (
    "file",
    "document_doi",
    "position",
    "scheme",
    "href_doi",
    "pmid",
    "mapped_doi",
    "object_dois",
    "identifier_state",
    "link_routes",
    "object_routes",
)
ISSUES = {"different_doi", "different_pmid", "unresolved_pmid", "embedded_only", "unavailable"}


def classify(link, pmid, mapped, objects):
    if link:
        if not objects:
            return "link_only"
        return "same_doi" if objects == {link} else "different_doi"
    if pmid:
        if not mapped:
            return "unresolved_pmid"
        if not objects:
            return "mapped_only"
        return "same_pmid" if objects == {mapped} else "different_pmid"
    return "embedded_only" if objects else "unavailable"


def evidence(directory, log, snapshot=None):
    """Use only unique mappings within the queried seed set. Preserve unresolved IDs."""
    seeds, routes = checked_routes(snapshot) if snapshot is not None else ({}, {})
    by_pmid = defaultdict(set)
    for d, s in seeds.items():
        if s["article_pmid"]:
            by_pmid[s["article_pmid"]].add(d)

    def status(a, n):
        if a not in seeds:
            return "not_queried"
        if (a, n) in routes:
            return "+".join(routes[a, n])
        return (
            "no_candidate"
            if seeds[a]["cr_usable"] and seeds[a]["med_matches"] == 1
            else "limited_lookup"
        )

    result = []
    for rec in log:
        raw = (Path(directory) / rec["file"]).read_bytes()
        check, _ = inspect(raw)
        n = check["notice_doi"]
        if not n:
            continue
        root = ET.fromstring(raw)
        for pos, item in enumerate(
            root.findall(
                "front/article-meta/related-article[@related-article-type='corrected-article']"
            ),
            1,
        ):
            v = item.get(HREF, "").strip()
            scheme = item.get("ext-link-type", "").strip().lower()
            link = doi(v)
            if link == n:
                link = ""
            pmid = v if scheme in {"pmid", "pubmed"} and re.fullmatch(r"[1-9][0-9]*", v) else ""
            ids = by_pmid.get(pmid, set())
            mapped = next(iter(ids)) if len(ids) == 1 and n not in ids else ""
            embedded = {doi(x.text) for x in item.findall(".//object-id")} - {n, ""}
            result.append(
                dict(
                    file=rec["file"],
                    document_doi=n,
                    position=str(pos),
                    scheme=scheme,
                    href_doi=link,
                    pmid=pmid,
                    mapped_doi=mapped,
                    object_dois=" | ".join(sorted(embedded)),
                    identifier_state=classify(link, pmid, mapped, embedded),
                    link_routes=status(link or mapped, n) if link or mapped else "",
                    object_routes=" | ".join(status(d, n) for d in sorted(embedded)),
                )
            )
    return result
