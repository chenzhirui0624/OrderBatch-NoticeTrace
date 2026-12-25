"""Compare observable features in dated copies of one story, without executing the page."""

import re
from datetime import datetime
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin

from .desk import _read
from .review import safe_url

INDEX = ("capture_id", "captured_utc", "page_url", "evidence_url", "file", "sha256")
FEATURES = ("probe_id", "kind", "label", "value")
COUNTS = ("capture_id", "sha256", "probe_id", "count")
DELTAS = ("earlier", "later", "probe_id", "from_count", "to_count", "transition")
SKIP = {"template", "style", "script", "noscript"}
TOKEN = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,79}")


def space(text):
    return " ".join(text.split())


class Elements(HTMLParser):
    """Use paragraph character data and literal HTTP(S) href destinations only."""

    def __init__(self, url):
        super().__init__(convert_charrefs=True)
        self.url = url
        self.base = ""
        self.skip = []
        self.current = None
        self.paragraphs = []
        self.links = []

    def close_p(self):
        if self.current:
            self.paragraphs.append(space("".join(self.current)))
        self.current = None

    def handle_starttag(self, tag, attrs):
        if tag in SKIP:
            self.skip.append(tag)
        elif not self.skip:
            if tag == "p":
                self.close_p()
                self.current = []
            elif tag == "br":
                self.handle_data(" ")
            elif tag in {"base", "a"}:
                v = dict(attrs).get("href")
                if v and v.strip():
                    if tag == "base" and not self.base:
                        self.base = urljoin(self.url, v.strip())
                    elif tag == "a":
                        self.links.append(v.strip())

    def handle_endtag(self, tag):
        if self.skip:
            if self.skip[-1] == tag:
                self.skip.pop()
        elif tag == "p":
            self.close_p()

    def handle_data(self, data):
        if not self.skip and self.current is not None:
            self.current.append(data)

    def addresses(self):
        for v in self.links:
            try:
                yield safe_url(urljoin(self.base or self.url, v))
            except ValueError:
                continue


def read_probes(path):
    probes = []
    seen = set()
    for r in _read(path, FEATURES):
        k, kind, value = r["probe_id"], r["kind"], r["value"]
        if k in seen or not TOKEN.fullmatch(k) or kind not in {"number", "phrase", "href"}:
            raise ValueError("Invalid probe or repeated ID")
        if kind == "number" and not re.fullmatch(
            r"(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]+)?", value
        ):
            raise ValueError("Enter the printed unsigned number exactly")
        if kind == "href":
            safe_url(value)
        seen.add(k)
        probes.append({name: r.get(name, "") for name in (*FEATURES, "label_zh")})
    if not probes:
        raise ValueError("No probes supplied")
    return probes


def read_manifest(path):
    entries = []
    seen = set()
    for r in _read(path, INDEX):
        k, stamp = r["capture_id"], r["captured_utc"]
        date = datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ")
        if not re.fullmatch(r"[0-9a-f]{64}", r["sha256"]) or not TOKEN.fullmatch(r["file"]):
            raise ValueError("Invalid file name or SHA-256")
        if not TOKEN.fullmatch(k) or k in seen or stamp != date.isoformat() + "Z":
            raise ValueError("Invalid capture ID, duplicate ID or invalid UTC timestamp")
        safe_url(r["evidence_url"])
        safe_url(r["page_url"])
        seen.add(k)
        entries.append({name: r[name] for name in INDEX})
    entries.sort(key=lambda r: r["captured_utc"])
    if (
        len(entries) < 2
        or len({r["captured_utc"] for r in entries}) != len(entries)
        or len({r["page_url"] for r in entries}) != 1
    ):
        raise ValueError("Use at least two distinct capture times for one page")
    return entries


def extract(raw, entry, probes):
    if sha256(raw).hexdigest() != entry["sha256"]:
        raise ValueError("HTML digest changed for " + entry["capture_id"])
    parser = Elements(entry["page_url"])
    parser.feed(raw.decode("utf-8-sig"))
    parser.close()
    parser.close_p()
    if not any(parser.paragraphs):
        raise ValueError("No paragraph text in " + entry["capture_id"])
    links = list(parser.addresses())
    rows = []
    for p in probes:
        v = p["value"]
        if p["kind"] == "number":
            pattern = re.compile(
                r"(?<![0-9])(?<![0-9][,.])" + re.escape(v) + r"(?![0-9]|[,.][0-9])"
            )
            n = sum(len(pattern.findall(s)) for s in parser.paragraphs)
        elif p["kind"] == "phrase":
            n = sum(s.casefold().count(space(v).casefold()) for s in parser.paragraphs)
        else:
            n = links.count(v)
        rows.append(
            dict(
                capture_id=entry["capture_id"],
                sha256=entry["sha256"],
                probe_id=p["probe_id"],
                count=str(n),
            )
        )
    return rows


def analyse(manifest, probes, *, html=None, observed=None):
    if (html is None) == (observed is None):
        raise ValueError("Supply HTML or an observation table")
    entries = read_manifest(manifest)
    tags = read_probes(probes)
    measurements = {}
    if html is not None:
        folder = Path(html).resolve()
        rows = []
        for entry in entries:
            src = (folder / entry["file"]).resolve()
            if src.parent != folder:
                raise ValueError("HTML document outside the selected folder")
            rows.extend(extract(src.read_bytes(), entry, tags))
    else:
        rows = _read(observed, COUNTS)
    for row in rows:
        key = row["capture_id"], row["probe_id"]
        if key in measurements or not re.fullmatch(r"0|[1-9][0-9]{0,8}", row["count"]):
            raise ValueError("Invalid or repeated observation")
        measurements[key] = {k: row[k] for k in COUNTS}
    data = []
    changes = []
    last = {}
    for e in entries:
        idx = e["capture_id"]
        for p in tags:
            k = p["probe_id"]
            r = measurements.pop((idx, k), None)
            if not r or r["sha256"] != e["sha256"]:
                raise ValueError("Missing observation or different capture digest")
            data.append(r)
            if k in last:
                prev = last[k]
                a, b = prev["count"], r["count"]
                transition = (
                    "unchanged"
                    if a == b
                    else "appeared"
                    if a == "0"
                    else "disappeared"
                    if b == "0"
                    else "count_changed"
                )
                changes.append(
                    dict(
                        earlier=prev["capture_id"],
                        later=idx,
                        probe_id=k,
                        from_count=a,
                        to_count=b,
                        transition=transition,
                    )
                )
            last[k] = r
    if measurements:
        raise ValueError("Observations outside the supplied page or probe list")
    return dict(captures=entries, probes=tags, counts=data, transitions=changes)


def for_story(rows, directory, summary):
    """Attach a validated set of count observations. The review key covers the supplied evidence."""
    import json

    evidence = analyse(
        directory / "manifest.csv", directory / "probes.csv", observed=directory / "counts.csv"
    )
    if {r["item_url"] for r in rows} != {evidence["captures"][0]["page_url"]}:
        raise ValueError("The dated copies must be for the exact story URL of every supplied row")
    summary["captures"] = len(evidence["captures"])
    summary["identity"] = sha256(
        json.dumps([summary["identity"], evidence], sort_keys=True).encode()
    ).hexdigest()
    return evidence
