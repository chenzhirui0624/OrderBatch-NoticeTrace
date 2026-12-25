"""Contrast document and candidate titles without resolving identity by title."""

from .desk import _article, _read
from .leads import PREFIX, normalize

FIELDS = (
    "file",
    "document_doi",
    "position",
    "candidate_doi",
    "roles",
    "candidate_title",
    "title_state",
)


def compare(notice, candidate):
    stem = PREFIX.sub("", normalize(notice), count=1)
    text = normalize(candidate)
    if len(stem.split()) < 5 or len(text.split()) < 5:
        return "insufficient"
    return "equal" if stem == text else "different"


def check_titles(genres, relations, source):
    index = {}
    for r in _read(source, ("article_doi", "title")):
        d = _article(r["article_doi"])
        if d in index:
            raise ValueError("Duplicate candidate DOI in the title file")
        index[d] = r["title"]
    titles = {r["file"]: r["title"] for r in genres}
    result = []
    for row in relations:
        candidates = {}
        for name in ("href_doi", "mapped_doi", "object_dois"):
            for d in row[name].split(" | "):
                if d:
                    candidates.setdefault(d, []).append(name)
        for d, values in candidates.items():
            result.append(
                dict(
                    file=row["file"],
                    document_doi=row["document_doi"],
                    position=row["position"],
                    candidate_doi=d,
                    roles=" | ".join(values),
                    candidate_title=index.get(d, ""),
                    title_state=compare(titles[row["file"]], index[d])
                    if d in index
                    else "not_supplied",
                )
            )
    return result
