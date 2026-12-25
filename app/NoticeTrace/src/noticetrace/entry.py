"""Validate one locally transcribed story and produce the three trace inputs."""

import csv
import json

from .desk import _article, _day
from .review import safe_url
from .trace import number

VERSION = "NoticeTrace-entry-1"
STORY = ("article_doi", "outlet", "item_url", "published", "edition")
CLAIM = ("locator", "quantity", "value", "unit")
NOTICE = ("notice_doi", "notice_date", "event_date", "source_url", "change_note")
VALUE = ("quantity", "before", "after", "unit")
OPTIONAL = {
    "item_url",
    "published",
    "edition",
    "notice_date",
    "event_date",
    "change_note",
    "source_url",
}


def validate_dict(obj, fields):
    if not isinstance(obj, dict) or set(obj) != set(fields):
        raise ValueError("Expected exactly: " + ", ".join(fields))


def fields(obj, names):
    result = {}
    for k in names:
        v = obj[k]
        if not isinstance(v, str) or not v.strip() and k not in OPTIONAL:
            raise ValueError(f"Missing or invalid text in {k}")
        v = v.strip()
        if len(v) > 2000 or any(ord(c) < 32 or 0xD800 <= ord(c) <= 0xDFFF for c in v):
            raise ValueError(f"Use a single short line for {k}")
        if k in ("value", "before", "after"):
            number(v)
            if v.startswith("+"):
                raise ValueError("Omit a leading plus sign")
        elif v.startswith(("+", "=", "-", "@")):
            raise ValueError(f"Unsupported leading character in {k}")
        if k in ("article_doi", "notice_doi"):
            v = _article(v)
            if not v.isascii() or not v.isprintable():
                raise ValueError("Use a printable ASCII DOI for the browser form")
        if k in ("published", "edition", "notice_date", "event_date"):
            _day(v)
        if v and k in ("source_url", "item_url"):
            safe_url(v)
        result[k] = v
    return result


def group(records, empty=False):
    if not isinstance(records, list) or len(records) > 100 or (not records and not empty):
        raise ValueError("Expected a list of up to 100 rows")
    return records


def unpack(data):
    validate_dict(data, ("format", "story", "passages", "notices"))
    if data["format"] != VERSION:
        raise ValueError("Wrong form version")
    validate_dict(data["story"], STORY)
    story = fields(data["story"], STORY)
    if story["edition"] and story["edition"] < story["published"]:
        raise ValueError("Edition date precedes publication")
    inputs = []
    for i, r in enumerate(group(data["passages"]), 1):
        validate_dict(r, CLAIM)
        inputs.append({"item_id": f"P{i:02}", **story, **fields(r, CLAIM)})
    a = story["article_doi"]
    seen = {a}
    events = []
    values = []
    for r in group(data["notices"]):
        validate_dict(r, (*NOTICE, "values"))
        event = fields(r, NOTICE)
        n = event["notice_doi"]
        if n in seen:
            raise ValueError("Duplicate or self-linked notice DOI")
        seen.add(n)
        events.append({"article_doi": a, **event})
        done = set()
        for rec in group(r["values"], empty=True):
            validate_dict(rec, VALUE)
            t = fields(rec, VALUE)
            if t["quantity"] in done:
                raise ValueError("Repeated quantity within a notice")
            done.add(t["quantity"])
            values.append({"article_doi": a, "notice_doi": n, **t})
    return inputs, events, values


def convert(data, out):
    items, events, values = unpack(data)
    out.mkdir(parents=True, exist_ok=False)
    for name, cols, rows in (
        ("items", ("item_id", *STORY, *CLAIM), items),
        ("events", ("article_doi", *NOTICE), events),
        ("values", ("article_doi", "notice_doi", *VALUE), values),
    ):
        with (out / (name + ".csv")).open("x", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    (out / "origins.txt").write_text(items[0]["article_doi"] + "\n", encoding="utf-8")


def render(example=None):
    from .entry_form import FORM
    from .trace_report import TEMPLATE

    if example is not None:
        unpack(example)
    review = TEMPLATE.replace("No index link", "Local entry only").replace(
        "无索引关联", "仅据本地录入"
    )
    plan = {
        "template": review,
        "sample": example,
        "version": VERSION,
        "keys": [STORY, CLAIM, NOTICE, VALUE],
    }
    v = json.dumps(plan, ensure_ascii=True, separators=(",", ":"))
    return FORM.replace(
        "%%PLAN%%", v.replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
    )
