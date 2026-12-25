"""Local review exports. Only explicitly supported observations can supply desk events."""

from .desk import _day, sources

BLANK = (
    "case_id",
    "article_doi",
    "notice_doi",
    "assessment",
    "source_url",
    "checked_utc",
    "method",
)
EVENTS = (
    "article_doi",
    "notice_doi",
    "source_url",
    "change_note",
    "change_note_zh",
    "case_id",
    "checked_utc",
    "method",
)


def prepare(rows, items=None):
    """Return blank forms and a narrow export for the articles in a supplied source list."""
    articles = {s["article_doi"] for s in sources(items)} if items else set()
    forms, events = [], []
    for i, row in enumerate(rows, 1):
        if row["status"] != "lead":
            continue
        a, n = row["possible_article_doi"], row["notice_doi"]
        forms.append(dict(case_id=f"T{i:03d}", article_doi=a, notice_doi=n))
        if a not in articles or row["assessment"] != "supported":
            continue
        when = _day(row["checked_utc"])
        method = row["method"]
        ident = row["case_id"]
        events.append(
            dict(
                article_doi=a,
                notice_doi=n,
                case_id=ident,
                source_url=row["source_url"],
                method=method,
                checked_utc=when,
                change_note=f"Local link review {ident} ({when}, {method}). Check what changed before deciding.",
                change_note_zh=f"本地配对记录 {ident}（{when}，{method}）。请阅读更正内容后再判断。",
            )
        )
    return forms, events
