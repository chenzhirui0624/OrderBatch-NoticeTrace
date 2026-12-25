"""Compare sets of publisher targets to a separate local list of observed links.

Absence of an observation is never a negative finding. An equality check does not
establish that the target or the document genre is correct.
"""

from collections import defaultdict

from .desk import _article, _read
from .review import safe_url

FIELDS = (
    "file",
    "document_doi",
    "flag",
    "target_state",
    "xml_count",
    "observed_count",
    "shared",
    "only_xml",
    "only_observed",
    "via_notice",
    "source_urls",
)


def state(typed, observed):
    if not observed:
        return "unobserved"
    if not typed:
        return "observed_only"
    if typed == observed:
        return "same"
    return "partial" if typed & observed else "disjoint"


def compare_targets(genre_rows, pairs, observations):
    """Return one row per file. Refuse ambiguous mappings between DOI and XML file."""
    seen = set()
    for r in genre_rows:
        n = r["document_doi"]
        if n and n in seen:
            raise ValueError("Use one XML file per document DOI for target comparison")
        seen.add(n)
    typed = defaultdict(set)
    for r in pairs:
        typed[r["notice_doi"]].add(r["article_doi"])
    observed = defaultdict(set)
    urls = defaultdict(set)
    for r in _read(observations, ("notice_doi", "article_doi", "source_url")):
        n = _article(r["notice_doi"])
        a = _article(r["article_doi"])
        if n not in seen or n == a or a in observed[n]:
            raise ValueError("Unknown document, self-link or duplicate observed target")
        urls[n].add(safe_url(r["source_url"]))
        observed[n].add(a)
    out = []

    def join(values):
        return " | ".join(sorted(values))

    for r in genre_rows:
        n = r["document_doi"]
        links = typed[n]
        other = observed[n]
        out.append(
            dict(
                file=r["file"],
                document_doi=n,
                flag=r["flag"],
                target_state=state(links, other),
                xml_count=str(len(links)),
                observed_count=str(len(other)),
                shared=join(links & other),
                only_xml=join(links - other),
                only_observed=join(other - links),
                # Only one additional typed edge. It cannot amend or promote a candidate.
                via_notice=join(
                    f"{mid} -> {a}" for mid in other - links for a in typed.get(mid, set()) & links
                ),
                source_urls=join(urls[n]),
            )
        )
    return out
