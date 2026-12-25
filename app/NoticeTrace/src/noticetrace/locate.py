"""Within-story passage ordering. Labels and notice metadata never enter the score."""

import csv
import html
import json
import math
import re
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from unicodedata import normalize

from .desk import _article
from .evaluate import checked_routes

SCHEMA = "noticetrace.locate/1"
IDENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,95}")
KEY = ("story_id", "article_doi")
PASSAGE = (*KEY, "passage_id", "tokens", "overlap", "bm25", "bm25_position", "overlap_position")
RANK = (
    *KEY,
    "passages",
    "title_terms",
    "bm25_state",
    "bm25_first",
    "bm25_list",
    "overlap_state",
    "overlap_first",
    "overlap_list",
    "notices",
)
NOTICE = (*KEY, "notice_doi", "route")


def tokens(text):
    """Strip markup, web addresses and DOI tokens before counting words."""
    text = normalize("NFKC", html.unescape(text)).casefold()
    text = re.sub(r"</?[a-z][^<>]*>", " ", text)
    text = re.sub(r"(?:https?://|www\.|(?:doi:\s*)?10\.\d{4,9}/)\S+", " ", text)
    return re.findall(r"[^\W_]+", text)


def terms(title):
    return sorted({s for s in tokens(title) if len(s) >= 3})


def identifier(x):
    if not isinstance(x, str) or not IDENT.fullmatch(x):
        raise ValueError(
            "Use 1–96 characters for story and passage IDs. Start with an ASCII letter or digit and use only letters, digits, dots, underscores or hyphens."
        )
    return x


def source_rows(path, required):
    with Path(path).open("r", encoding="utf-8-sig", newline="") as f:
        rows = csv.DictReader(f)
        fields = rows.fieldnames or []
        if len(set(fields)) != len(fields) or not set(required) <= set(fields):
            raise ValueError("Require unique headers including " + ", ".join(required))
        for row in rows:
            if None in row or None in row.values():
                raise ValueError(f"Wrong number of fields at line {rows.line_num}")
            yield [row[k].strip() for k in required]


def project(queries, passages):
    """Queries are (story, DOI, title). Passages are (story, passage ID, text)."""
    pool = defaultdict(dict)
    display = defaultdict(dict)
    for story, pid, text in passages:
        if identifier(pid) in pool[identifier(story)] or not text.strip():
            raise ValueError("Use unique passage IDs within stories and nonempty text")
        pool[story][pid] = Counter(tokens(text))
        display[story][pid] = text
    sources = {}
    for story, article, title in queries:
        k = identifier(story), _article(article)
        if k in sources:
            raise ValueError("Repeated story and article DOI")
        sources[k] = title
    if not sources or {k[0] for k in sources} != set(pool):
        raise ValueError("Supply the same nonempty story set in the two tables")
    records = []
    for (story, article), title in sorted(sources.items()):
        words = terms(title)
        candidates = []
        for pid, count in sorted(pool[story].items()):
            candidates.append(
                dict(passage_id=pid, length=sum(count.values()), tf=[count[t] for t in words])
            )
        records.append(
            dict(story_id=story, article_doi=article, title=title, candidates=candidates)
        )
    return dict(schema=SCHEMA, queries=records), dict(display)


def prepare(queries, passages):
    return project(
        source_rows(queries, (*KEY, "title")),
        source_rows(passages, ("story_id", "passage_id", "text")),
    )


def validated(features):
    if (
        not isinstance(features, dict)
        or features.get("schema") != SCHEMA
        or not isinstance(features.get("queries"), list)
        or not features["queries"]
    ):
        raise ValueError("Expected nonempty NoticeTrace passage counts")
    result = {}
    pools = {}
    for q in features["queries"]:
        if (
            not isinstance(q, dict)
            or not isinstance(q.get("title"), str)
            or not isinstance(q.get("candidates"), list)
            or not q["candidates"]
        ):
            raise ValueError("Invalid passage query")
        story = identifier(q.get("story_id"))
        k = (story, _article(q.get("article_doi")))
        if k in result:
            raise ValueError("Repeated passage query")
        words = terms(q["title"])
        lengths = {}
        records = []
        for d in q["candidates"]:
            if not isinstance(d, dict):
                raise ValueError("Invalid passage record")
            pid = identifier(d.get("passage_id"))
            size = d.get("length")
            tf = d.get("tf")
            if (
                pid in lengths
                or type(size) is not int
                or not 0 <= size <= 1_000_000_000
                or not isinstance(tf, list)
                or len(tf) != len(words)
                or not all(type(v) is int and v >= 0 for v in tf)
                or sum(tf) > size
            ):
                raise ValueError("Invalid passage ID, length or frequency vector")
            lengths[pid] = size
            records.append((pid, size, tf))
        if pools.setdefault(story, lengths) != lengths:
            raise ValueError("Passages or lengths differ within the same story")
        result[k] = (q["title"], words, sorted(records))
    return result


def order(scores, usable):
    """No tie-breaking by ID. A tied block occupies its full width or is withheld."""
    if not usable:
        return "no_title", "", [], {}
    levels = defaultdict(list)
    for pid, v in scores.items():
        if v > 0:
            levels[v].append(pid)
    if not levels:
        return "no_overlap", "", [], {}
    position = {}
    shortlist = []
    for v in sorted(levels, reverse=True):
        block = sorted(levels[v])
        rank = len(position) + 1
        if rank - 1 + len(block) <= 2:
            shortlist.extend(block)
        position.update({p: str(rank) for p in block})
    best = levels[max(levels)]
    if len(best) != 1:
        return "tie", "", shortlist, position
    return ("single" if len(scores) == 1 else "unique"), best[0], shortlist, position


def scores(words, records):
    """Okapi BM25 with positive IDF. Ties after rounding to 12 decimal places."""
    n = len(records)
    mean = sum(length for _, length, _ in records) / n or 1.0
    weights = []
    for i in range(len(words)):
        df = sum(tf[i] > 0 for _, _, tf in records)
        weights.append(math.log1p((n - df + 0.5) / (df + 0.5)))
    bm = {}
    overlap = {}
    for pid, length, tf in records:
        norm = 1.2 * (0.25 + 0.75 * length / mean)
        value = math.fsum(w * f * 2.2 / (f + norm) for f, w in zip(tf, weights) if f)
        bm[pid] = round(value, 12)
        overlap[pid] = sum(f > 0 for f in tf)
    return bm, overlap


def rank(features, snapshot=None):
    source = validated(features)
    ranked = []
    details = []
    links = []
    counts = defaultdict(list)
    for (story, article), (_, words, records) in sorted(source.items()):
        bm, overlap = scores(words, records)
        base = dict(story_id=story, article_doi=article)
        row = dict(**base, passages=str(len(records)), title_terms=str(len(words)), notices="")
        positions = {}
        for method, values in [("bm25", bm), ("overlap", overlap)]:
            state, first, shortlist, positions[method] = order(values, bool(words))
            row[method + "_state"] = state
            row[method + "_first"] = first
            row[method + "_list"] = "|".join(shortlist)
        ranked.append(row)
        for pid, length, _ in records:
            details.append(
                dict(
                    **base,
                    passage_id=pid,
                    tokens=str(length),
                    overlap=str(overlap[pid]),
                    bm25=f"{bm[pid]:.12f}",
                    bm25_position=positions["bm25"].get(pid, ""),
                    overlap_position=positions["overlap"].get(pid, ""),
                )
            )
    if snapshot is not None:
        seeds, routes = checked_routes(snapshot)
        for (article, n), via in sorted(routes.items()):
            counts[article].append((n, "+".join(via)))
        for r in ranked:
            article = r["article_doi"]
            if article not in seeds:
                raise ValueError("Snapshot does not cover all source papers")
            r["notices"] = str(len(counts[article]))
            for n, route in counts[article]:
                links.append(
                    dict(story_id=r["story_id"], article_doi=article, notice_doi=n, route=route)
                )
    stats = dict(
        queries=len(ranked),
        stories=len({r["story_id"] for r in ranked}),
        passage_scores=len(details),
        with_lookup=snapshot is not None,
        notice_rows=len(links),
        bm25=dict(Counter(r["bm25_state"] for r in ranked)),
        overlap=dict(Counter(r["overlap_state"] for r in ranked)),
    )
    return ranked, details, links, stats


def material(features, display, ranked, details, links):
    """Bind the reader to the exact local text, counts, results and notice context."""
    keyed = defaultdict(list)
    notices = defaultdict(list)
    for r in details:
        keyed[(r["story_id"], r["article_doi"])].append(r)
    for r in links:
        notices[(r["story_id"], r["article_doi"])].append(r)
    queries = validated(features)
    rows = []
    for r in ranked:
        k = (r["story_id"], r["article_doi"])
        title, words, records = queries[k]
        fields = {pid: [w for w, f in zip(words, tf) if f] for pid, _, tf in records}
        doc = [dict(**d, matched=fields[d["passage_id"]]) for d in keyed[k]]
        rows.append(dict(**r, title=title, choices=doc, links=notices[k]))
    data = {"rows": rows, "text": display}
    data["identity"] = sha256(
        json.dumps(data, ensure_ascii=True, sort_keys=True).encode()
    ).hexdigest()
    return data
