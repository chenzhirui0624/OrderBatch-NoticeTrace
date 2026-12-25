"""Find paired wording in paragraphs and preserve nested occurrences for review."""

import json
import re
from collections import Counter
from hashlib import sha256
from pathlib import Path
from unicodedata import normalize

from .desk import _article, _read, queue
from .intake import Article, intake
from .pdf_links import resolver

FIELDS = ("probe_id", "item_id", "article_doi", "notice_doi", "before", "after")
COLUMNS = (
    *FIELDS,
    "item_url",
    "published",
    "paragraphs",
    "prior",
    "revised",
    "nested",
    "with_link",
    "result",
)
POSITIONS = ("probe_id", "version", "paragraph", "start", "end", "linked", "nested")
SKIP = {"style", "script", "template", "noscript"}


def fold(value):
    return normalize("NFC", " ".join(value.casefold().split()))


def matches(text, needle):
    pattern = r"(?<!\w)" + re.escape(needle) + r"(?!\w)"
    return [[m.start(), m.end()] for m in re.finditer(pattern, text)]


class Paragraphs(Article):
    """The saved intake projection and paragraph stream share a region."""

    def __init__(self, scope):
        super().__init__(scope)
        self.pars = []
        self.block = None
        self.skipping = []

    def handle_starttag(self, tag, attrs):
        super().handle_starttag(tag, attrs)
        if tag in SKIP:
            self.skipping.append(tag)
        if self.skipping or not self.articles or self.scope and not any(self.blocks):
            return
        if tag == "p":
            self.finish()
            self.block = ([], set())
        if self.block:
            if tag == "br":
                self.handle_data(" ")
            if tag == "a":
                self.block[1].add(resolver((dict(attrs).get("href") or "").strip()))

    def handle_data(self, data):
        if self.block and not self.skipping:
            self.block[0].append(data)

    def finish(self):
        if self.block:
            text, links = self.block
            self.pars.append((fold("".join(text)), links))
        self.block = None

    def handle_endtag(self, tag):
        if self.skipping:
            if self.skipping[-1] == tag:
                self.skipping.pop()
        elif tag in {"article", "div", "p"}:
            self.finish()
        super().handle_endtag(tag)


def read_blocks(folder, scope, page):
    f = Path(folder) / page["file"]
    if f.parent != Path(folder) or "\\" in page["file"] or f.is_symlink() or not f.is_file():
        raise ValueError("Expected a local regular file for each probed page")
    raw = f.read_bytes()
    if sha256(raw).hexdigest() != page["sha256"]:
        raise ValueError("Page digest changed")
    parser = Paragraphs(scope)
    parser.feed(raw.decode("utf-8-sig"))
    parser.close()
    parser.finish()
    if any(page[k] != v for k, v in parser.info.items()) or not parser.pars:
        raise ValueError("Article structure changed or no paragraphs")
    return parser.pars


def roster(data, snapshot, probes):
    _, items, links, _ = intake(data)
    keys = {
        (r["item_id"], r["article_doi"], r["notice_doi"]): r
        for r in queue(snapshot, items)
        if r["notice_doi"]
    }
    pages = {r["page_id"]: r for r in data["pages"]}
    lookup = {r["item_id"]: pages[r["page_id"]] for r in links}
    taken = set()
    result = []
    for row in _read(probes, FIELDS):
        r = {k: row[k] for k in FIELDS}
        name = r["probe_id"]
        if (
            not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", name)
            or name in taken
            or fold(r["before"]) == fold(r["after"])
        ):
            raise ValueError("Use unique probe IDs and two distinguishable phrases")
        taken.add(name)
        for k in ["article_doi", "notice_doi"]:
            r[k] = _article(r[k])
        if tuple(r[k] for k in FIELDS[1:4]) not in keys:
            raise ValueError("Probe is not attached to this page, article and notice")
        page = lookup[r["item_id"]]
        result.append((r, page))
    if not result:
        raise ValueError("No phrase probes")
    return result


def scan(data, roster, folder):
    cache = {}
    observations = []
    for r, page in roster:
        k = page["page_id"]
        if k not in cache:
            cache[k] = read_blocks(folder, data["scope"], page)
        blocks = cache[k]
        hits = []
        for i, (t, links) in enumerate(blocks, 1):
            spans = {s: matches(t, fold(r[s])) for s in ("before", "after")}
            if any(spans.values()):
                hits.append(
                    dict(paragraph=i, length=len(t), linked=r["article_doi"] in links, **spans)
                )
        observations.append(dict(probe_id=r["probe_id"], paragraphs=len(blocks), hits=hits))
    return observations


def validate(h, total, last, r):
    if (
        not isinstance(h, dict)
        or type(h.get("paragraph")) is not int
        or not last < h["paragraph"] <= total
        or type(h.get("length")) is not int
        or type(h.get("linked")) is not bool
    ):
        raise ValueError("Invalid paragraph record")
    for name in ("before", "after"):
        if not isinstance(h.get(name), list):
            raise ValueError("Expected a list of phrase spans")
        previous = 0
        for pair in h[name]:
            if (
                not isinstance(pair, list)
                or len(pair) != 2
                or not all(type(v) is int for v in pair)
                or not previous <= pair[0] < pair[1] <= h["length"]
                or pair[1] - pair[0] != len(fold(r[name]))
            ):
                raise ValueError("Invalid phrase location")
            previous = pair[1]
    if not (h["before"] or h["after"]):
        raise ValueError("Empty occurrence")
    return h["paragraph"]


def locate(r, obs):
    if (
        not isinstance(obs, dict)
        or obs.get("probe_id") != r["probe_id"]
        or type(obs.get("paragraphs")) is not int
        or obs["paragraphs"] < 1
        or not isinstance(obs.get("hits"), list)
    ):
        raise ValueError("Missing or mismatched phrase counts")
    last = 0
    for h in obs["hits"]:
        last = validate(h, obs["paragraphs"], last, r)
        for v, other in (("before", "after"), ("after", "before")):
            for a, b in h[v]:
                outer = [(x, y) for x, y in h[other] if x <= a and b <= y]
                if any(fold(r[other])[a - x : b - x] != fold(r[v]) for x, y in outer):
                    raise ValueError("Contradictory nested spans")
                yield dict(
                    probe_id=r["probe_id"],
                    version=v,
                    paragraph=str(last),
                    start=str(a),
                    end=str(b),
                    linked="yes" if h["linked"] else "no",
                    nested="yes" if outer else "no",
                )


def check(data, snapshot, probes, *, folder=None, observed=None):
    pairs = roster(data, snapshot, probes)
    payload = [(r, p["sha256"], p["item_url"], p["published"], data["scope"]) for r, p in pairs]
    identity = sha256(json.dumps(payload, ensure_ascii=True, sort_keys=True).encode()).hexdigest()
    if folder is not None:
        observed = dict(
            schema="noticetrace.phrases.1",
            identity=identity,
            observations=scan(data, pairs, folder),
        )
    if (
        not isinstance(observed, dict)
        or observed.get("schema") != "noticetrace.phrases.1"
        or observed.get("identity") != identity
        or not isinstance(observed.get("observations"), list)
        or len(observed["observations"]) != len(pairs)
    ):
        raise ValueError("Phrase counts do not match this batch")
    rows = []
    locations = []
    for (r, p), obs in zip(pairs, observed["observations"]):
        positions = list(locate(r, obs))
        counts = Counter(z["version"] for z in positions if z["nested"] == "no")
        state = "both" if len(counts) == 2 else next(iter(counts), "neither")
        n = sum(z["linked"] == "yes" and z["nested"] == "no" for z in positions)
        rows.append(
            dict(
                **r,
                item_url=p["item_url"],
                published=p["published"],
                paragraphs=str(obs["paragraphs"]),
                prior=str(counts["before"]),
                revised=str(counts["after"]),
                nested=str(len(positions) - sum(counts.values())),
                with_link=str(n),
                result=state,
            )
        )
        locations.extend(positions)
    summary = dict(
        probes=len(rows),
        occurrences=len(locations),
        status=dict(Counter(r["result"] for r in rows)),
    )
    return observed, rows, locations, summary
