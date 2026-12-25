"""Network-free extraction of exact counterpart hrefs from a local HTML capture."""

import hashlib
from html.parser import HTMLParser
from urllib.parse import unquote, urljoin, urlsplit

from .collect import doi
from .review import safe_url


class _Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.base = ""
        self.hrefs = []
        self.ignored = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"template", "noscript", "script", "style"}:
            self.ignored += 1
        if self.ignored:
            return
        href = (dict(attrs).get("href") or "").strip()
        if tag == "base" and href and not self.base:
            self.base = href
        if tag == "a" and href:
            self.hrefs.append(href)

    def handle_endtag(self, tag):
        if tag in {"template", "noscript", "script", "style"}:
            self.ignored = max(0, self.ignored - 1)


def _key(url):
    u = urlsplit(safe_url(url))
    return (u.netloc.lower(), u.path.rstrip("/"), u.query)


def scan(raw, page_url, target_doi, target_url):
    """Extract candidates only. Confirm the page identity and context before coding."""
    target = doi(target_doi)
    if not target:
        raise ValueError("A valid target DOI is required")
    page = _Page()
    page.feed(raw.decode("utf-8", errors="replace"))
    page.close()
    origin = safe_url(page_url)
    base = urljoin(origin, page.base)
    expected_url = _key(target_url)
    if expected_url[0] in {"doi.org", "dx.doi.org"} and doi(target_url) != target:
        raise ValueError("Resolver URL does not identify the requested DOI")
    if expected_url == _key(origin):
        raise ValueError("Source and target URLs must be distinct")
    hits = []
    for href in page.hrefs:
        try:
            absolute = urljoin(base, href)
            key = _key(absolute)
            parts = urlsplit(absolute)
        except ValueError:
            continue
        if key[0] in {"doi.org", "dx.doi.org"} and doi(unquote(parts.path[1:])) == target:
            hits.append({"href": absolute, "basis": "doi_resolver"})
        elif key == expected_url:
            hits.append({"href": absolute, "basis": "publisher_url"})
    return {
        "sha256": hashlib.sha256(raw).hexdigest(),
        "page_url": page_url,
        "target_doi": target,
        "target_url": target_url,
        "n_anchors": len(page.hrefs),
        "hits": hits,
    }
