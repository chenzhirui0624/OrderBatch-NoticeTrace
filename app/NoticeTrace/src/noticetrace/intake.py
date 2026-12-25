"""Inventory explicit DOI resolver anchors in saved, UTF-8 news articles.

This is an offline adapter. No URL is opened. It cannot infer who relied on
a link or detect statements that have no link.
"""

import re
from collections import Counter, defaultdict
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

from .collect import doi
from .desk import _article, _day, _read
from .pdf_links import resolver
from .review import safe_url

COLUMNS = ("page_id", "file", "outlet", "published", "item_url")
PAGE_FIELDS = (*COLUMNS, "sha256", "status", "occurrences", "unique")
LINK_FIELDS = ("page_id", "article_doi", "position", "item_id")
SCHEMA = "noticetrace.intake.1"


def path_hint(url):
    """Observe a DOI-shaped path outside DOI resolvers. Do not trim or resolve it."""
    try:
        parts = urlsplit(url)
        if (
            parts.scheme not in ("http", "https")
            or not parts.hostname
            or parts.username is not None
            or parts.hostname in {"doi.org", "dx.doi.org"}
        ):
            return None
        path = unquote(parts.path, errors="strict")
    except ValueError:
        return None
    match = re.search(r"/(10\.[0-9]{4,9}/.+)$", path)
    if match and doi(match[1]) and re.fullmatch("[a-z0-9._-]+", parts.hostname):
        return [parts.hostname, doi(match[1])]
    return None


class Article(HTMLParser):
    def __init__(self, scope, hints=False):
        super().__init__()
        self.scope = scope
        self.info = {"articles": 0, "regions": 0, "urls": [], "dates": [], "links": []}
        if hints:
            self.info["path_hints"] = []
        self.articles = 0
        self.blocks = []

    def handle_starttag(self, tag, attrs):
        att = dict(attrs)
        info = self.info
        if tag == "meta":
            key = (att.get("property") or "").lower()
            for k, v in [("og:url", "urls"), ("article:published_time", "dates")]:
                if key == k:
                    info[v].append((att.get("content") or "").strip())
        if tag == "article":
            info["articles"] += 1
            self.articles += 1
        if not self.articles:
            return
        if tag == "div":
            inside = bool(self.scope and self.scope in (att.get("class") or "").split())
            self.blocks.append(inside)
            info["regions"] += int(inside)
        if tag == "a" and (not self.scope or any(self.blocks)):
            href = (att.get("href") or "").strip()
            if resolver(href):
                info["links"].append(resolver(href))
            elif "path_hints" in info:
                hint = path_hint(href)
                if hint:
                    info["path_hints"].append(hint)

    def handle_endtag(self, tag):
        if tag == "div" and self.blocks:
            self.blocks.pop()
        if tag == "article" and self.articles:
            self.articles -= 1
            self.blocks = []


def records(path):
    pages = []
    ids = set()
    urls = set()
    for page in _read(path, COLUMNS):
        k = page["page_id"]
        name = page["file"]
        key = page["item_url"]
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", k) or k in ids or key in urls:
            raise ValueError("Use distinct page IDs and URLs")
        if name in {".", ".."} or Path(name).name != name or "\\" in name:
            raise ValueError("Supply a plain local filename")
        safe_url(key)
        _day(page["published"])
        ids.add(k)
        urls.add(key)
        pages.append({f: page[f] for f in COLUMNS})
    if not pages:
        raise ValueError("No pages in the manifest")
    return pages


def project(manifest, folder, scope="", identity=False, hints=False):
    if not isinstance(scope, str) or re.search(r"\s", scope):
        raise ValueError("Use one CSS class token for the article div")
    docs = []
    for page in records(manifest):
        path = Path(folder) / page["file"]
        if not path.is_file():
            docs.append(dict(page, status="unavailable", sha256=""))
            continue
        raw = path.read_bytes()
        digest = sha256(raw).hexdigest()
        try:
            value = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            docs.append(dict(page, status="invalid_utf8", sha256=digest))
            continue
        parser = Article(scope, hints)
        parser.feed(value)
        parser.close()
        docs.append(dict(page, status="parsed", sha256=digest, **parser.info))
    return dict(schema=SCHEMA, scope=scope, identity=identity, pages=docs)


def intake(data):
    if (
        not isinstance(data, dict)
        or data.get("schema") != SCHEMA
        or not isinstance(data.get("identity"), bool)
        or not isinstance(data.get("scope"), str)
        or not isinstance(data.get("pages"), list)
        or not data["pages"]
    ):
        raise ValueError("Expected a nonempty noticetrace.intake.1 projection")
    seen, urls = set(), set()
    files, items, links = [], [], []
    for row in data["pages"]:
        if not isinstance(row, dict) or not all(
            isinstance(row.get(k), str) and row[k].strip() for k in (*COLUMNS, "status")
        ):
            raise ValueError("Incomplete page record")
        k = row["page_id"]
        if (
            not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", k)
            or k in seen
            or row["item_url"] in urls
        ):
            raise ValueError("Use distinct page IDs and URLs")
        seen.add(k)
        urls.add(safe_url(row["item_url"]))
        _day(row["published"])
        status = row["status"]
        if (
            status not in ("parsed", "unavailable", "invalid_utf8")
            or not isinstance(row.get("sha256"), str)
            or (status != "unavailable" and not re.fullmatch("[a-f0-9]{64}", row["sha256"]))
        ):
            raise ValueError("Unsupported source status or digest")
        groups = defaultdict(list)
        if status == "parsed":
            if not all(
                isinstance(row.get(f), list) and all(isinstance(s, str) for s in row[f])
                for f in ("links", "dates", "urls")
            ):
                raise ValueError("Invalid page observations")
            if row.get("articles") != 1 or data["scope"] and row.get("regions") != 1:
                status = "ambiguous_scope"
            elif data["identity"] and (
                row["urls"] != [row["item_url"]]
                or [s[:10] for s in row["dates"]] != [row["published"]]
            ):
                status = "identity_mismatch"
            else:
                status = "included"
                for pos, a in enumerate(row["links"], 1):
                    if _article(a) != a:
                        raise ValueError("Expected normalized DOI")
                    groups[a].append(pos)
        count = sum(map(len, groups.values()))
        files.append(
            {
                **{f: row[f] for f in COLUMNS},
                "sha256": row["sha256"],
                "status": status,
                "occurrences": str(count),
                "unique": str(len(groups)),
            }
        )
        for a, ii in groups.items():
            key = f"{k}-{ii[0]:03d}"
            where = ", ".join(map(str, ii))
            items.append(
                dict(
                    item_id=key,
                    article_doi=a,
                    outlet=row["outlet"],
                    published=row["published"],
                    item_url=row["item_url"],
                    locator="DOI link positions in article: " + where,
                    locator_zh="文内 DOI 解析链接的序号为 " + where,
                )
            )
            links.extend(
                dict(item_id=key, page_id=k, position=str(pos), article_doi=a) for pos in ii
            )
    return (
        files,
        items,
        links,
        dict(
            pages=len(files),
            statuses=dict(Counter(f["status"] for f in files)),
            links=len(links),
            items=len(items),
            dois=len({r["article_doi"] for r in items}),
        ),
    )
