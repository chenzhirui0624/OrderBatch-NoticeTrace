"""Read public digest pages once at low rate. No remote links from articles are followed."""

import json
import re
import subprocess
import sys
import time
from collections import Counter
from datetime import date, datetime, timezone
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET

BASE = "https://www.muser.press/"
INDEX = BASE + "sitemap_index.xml"
OUT = Path(__file__).resolve().parents[1] / "examples/digest"
PROBE = BASE + "2025/05/09/climate-science-digest-may-9-2025/"
SAMPLE = re.compile(
    re.escape(BASE) + r"(2025/[01][0-9]/[0-3][0-9])/climate-science-digest-[a-z0-9%_-]+/?"
)


def eligible(u):
    m = SAMPLE.fullmatch(u)
    if not m:
        return False
    try:
        date.fromisoformat(m[1].replace("/", "-"))
    except ValueError:
        return False
    return True


def save(f, d):
    content = json.dumps(d, sort_keys=True, ensure_ascii=False, indent=2) + "\n"
    with f.open("x", encoding="utf-8") as fp:
        fp.write(content)


def load(f):
    return json.loads(f.read_text(encoding="utf-8"))


def get(cache, url):
    if not url.startswith(BASE):
        raise ValueError("Unknown host")
    name = sha256(url.encode()).hexdigest()
    file = cache / (name + ".raw")
    meta = cache / (name + ".json")
    if not meta.exists():
        time.sleep(2.3)
        p = subprocess.run(
            [
                "curl",
                "--compressed",
                "--proto",
                "=https",
                "--connect-timeout",
                "12",
                "--max-time",
                "40",
                "-sS",
                "-w",
                "%{http_code}\\t%{content_type}",
                "-o",
                str(file),
                url,
            ],
            capture_output=True,
        )
        code, mime = (p.stdout.decode() + "\t").split("\t")[:2]
        body = file.read_bytes() if file.exists() else b""
        result = dict(
            url=url,
            status=int(code or 0) if not p.returncode else 0,
            mime=mime,
            sha256=sha256(body).hexdigest(),
            time=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            bytes=len(body),
        )
        save(meta, result)
        if code == "429":
            time.sleep(65)
    info = load(meta)
    data = file.read_bytes() if file.exists() else b""
    if info["url"] != url or info["sha256"] != sha256(data).hexdigest():
        raise ValueError("Saved response drift")
    return info, data


def fetch(root, url):
    receipts = []
    for i in range(3):
        cache = root / ("retry" + str(i)) if i else root
        cache.mkdir(parents=True, exist_ok=True)
        item, body = get(cache, url)
        receipts.append(item)
        if item["status"] not in {0, 408, 429, 500, 502, 503, 504}:
            break
    return receipts, body


def sitemap(root):
    log, content = fetch(root, INDEX)
    if log[-1]["status"] != 200:
        raise ValueError("Unavailable index")
    links = sorted(
        {
            x.text
            for x in ET.fromstring(content).findall("{*}sitemap/{*}loc")
            if re.fullmatch(re.escape(BASE) + r"post-sitemap\d+\.xml", x.text)
        }
    )
    if not links:
        raise ValueError("Empty sitemap")
    sources = []
    all_pages = []
    for url in links:
        log0, page = fetch(root, url)
        if log0[-1]["status"] != 200:
            raise ValueError("Unavailable sitemap")
        urls = [x.text for x in ET.fromstring(page).findall("{*}url/{*}loc")]
        match = sorted(u for u in urls if eligible(u))
        sources.append(dict(receipts=log0, listed=len(urls), matched=match))
        all_pages.extend(urls)
        print(url, len(urls), len(match), flush=True)
    selected = sorted(set(u for u in all_pages if eligible(u)))
    print(len(all_pages), len(selected), PROBE in selected, flush=True)
    return dict(
        index=log,
        sitemaps=sources,
        all_listed=len(all_pages),
        repeated=len(all_pages) - len(set(all_pages)),
        selected=selected,
    )


def acquire(root):
    OUT.mkdir(exist_ok=True)
    frame = sitemap(root)
    if not (OUT / "frame.json").exists():
        save(OUT / "frame.json", frame)
    if load(OUT / "frame.json") != frame:
        raise ValueError("Source changed")
    items = []
    for i, url in enumerate(frame["selected"], 1):
        log, raw = fetch(root, url)
        items.append(dict(id=f"G{i:03}", receipts=log))
        print(items[-1]["id"], log[-1]["status"], log[-1]["bytes"], flush=True)
        if i >= 4 and Counter(x["receipts"][-1]["status"] for x in items[-4:])[429] >= 3:
            raise RuntimeError("Please respect server response")
    if not (OUT / "ledger.json").exists():
        save(OUT / "ledger.json", items)
    if load(OUT / "ledger.json") != items:
        raise ValueError("New data")


if __name__ == "__main__":
    acquire(Path(sys.argv[1]))
