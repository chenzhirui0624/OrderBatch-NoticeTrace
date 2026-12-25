"""Check unmodified title proposals against every publisher target in the earlier cohort."""

import argparse
import csv
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit

from article_cohort import JOURNALS
from publisher_sample import fetch

from noticetrace.jats import inspect
from noticetrace.leads import screen

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "examples/cohort"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def expected():
    out = {}
    for name, kind in [("articles", "article"), ("notices", "notice")]:
        d = load(HERE / (name + ".json"))
        for r in d["catalogue"]:
            key = r[kind + "_doi"]
            if key in out:
                raise ValueError("Duplicate DOI")
            out[key] = (JOURNALS[r["journal"]], r["date"][:4], kind)
    return out


def queries():
    for name in ("articles", "notices"):
        for r in load(HERE / (name + ".json"))["requests"]:
            url = urlsplit(r["url"])
            q = dict(parse_qsl(url.query))
            q["fl"] = "id,journal,publication_date,title"
            yield "https://api.plos.org/search?" + urlencode(q), r["total"]


def collect(path, cache):
    path.mkdir(parents=True, exist_ok=False)
    cache.mkdir(parents=True, exist_ok=True)
    rows = []
    requests = []
    for url, n in queries():
        data, meta = fetch(url, cache)
        if meta["status"] != 200:
            raise ValueError(meta)
        reply = json.loads(data)["response"]
        if reply["start"] or reply["numFound"] != n or len(reply["docs"]) != n:
            raise ValueError("Changed PLOS listing")
        requests.append(dict(**meta, total=n))
        for entry in reply["docs"]:
            title = entry.get("title", "")
            if not isinstance(title, str):
                raise ValueError("Unexpected title")
            if title.lstrip().startswith(("=", "+", "-", "@")):
                title = "'" + title
            rows.append(
                [entry["journal"], entry["id"].lower(), entry["publication_date"][:4], title]
            )
        print(meta["time"], n, flush=True)
    rows.sort(key=lambda r: r[1])
    if [(r[1], r[0], r[2]) for r in rows] != sorted((k, v[0], v[1]) for k, v in expected().items()):
        raise ValueError("Listing membership changed")
    with (path / "catalogue.csv").open("x", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["journal", "doi", "year", "title"])
        w.writerows(rows)
    (path / "sources.json").write_text(json.dumps(requests, indent=2) + "\n", encoding="utf-8")


def analyze(path=HERE / "screen", details=None):
    requests = load(path / "sources.json")
    if [(r["url"], r["total"]) for r in requests] != list(queries()) or not all(
        r["status"] == 200 and len(r["sha256"]) == 64 for r in requests
    ):
        raise ValueError("Unexpected title provenance")
    catalogue = path / "catalogue.csv"
    with catalogue.open(encoding="utf-8", newline="") as f:
        c = csv.DictReader(f)
        if c.fieldnames != ["journal", "doi", "year", "title"]:
            raise ValueError("Unexpected inputs to title search")
        actual = [(r["doi"], r["journal"], r["year"]) for r in c]
    frame = expected()
    if actual != sorted((k, v[0], v[1]) for k, v in frame.items()):
        raise ValueError("Cohort DOI, journal or year changed")
    # Only the 4-column table reaches the matcher.
    rows, counts = screen(catalogue)
    screened = {r["notice_doi"]: r for r in rows}
    if len(screened) != len(rows):
        raise ValueError("Nonunique notice")
    articles = {d for d, v in frame.items() if v[2] == "article"}
    targets = {}
    for xml in sorted((HERE / "notices_xml").glob("*.xml")):
        doc, pairs = inspect(xml.read_bytes())
        if len(pairs) != 1 or doc["status"] != "included" or doc["notice_doi"] in targets:
            raise ValueError("Unexpected XML relation")
        targets[doc["notice_doi"]] = pairs[0]["article_doi"]
    if set(targets) != (set(frame) - articles):
        raise ValueError("Missing XML evidence")
    allrows = []
    for n in sorted(set(targets) | set(screened)):
        row = screened.get(n, {})
        proposal = row.get("possible_article_doi", "")
        actual = targets.get(n, "")
        group = (
            "non_notice" if n not in targets else "in_frame" if actual in articles else "outside"
        )
        status = (
            "correct" if proposal and proposal == actual else "wrong" if proposal else "no_proposal"
        )
        allrows.append(
            dict(
                journal=frame[n][0],
                notice_doi=n,
                xml_target=actual,
                group=group,
                proposed_doi=proposal,
                rule=row.get("status", "no_prefix"),
                outcome=status,
            )
        )
    if details:
        with details.open("x", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=allrows[0], lineterminator="\n")
            w.writeheader()
            w.writerows(allrows)

    def count(items):
        result = {}
        for kind in ("in_frame", "outside", "non_notice"):
            subset = [r for r in items if r["group"] == kind]
            result[kind] = dict(
                n=len(subset),
                outcome=dict(Counter(r["outcome"] for r in subset)),
                rule=dict(Counter(r["rule"] for r in subset)),
            )
        return result

    return dict(
        catalogue_sha256=sha256(catalogue.read_bytes()).hexdigest(),
        screen=counts,
        total=count(allrows),
        by_journal={j: count([r for r in allrows if r["journal"] == j]) for j in JOURNALS.values()},
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--details", type=Path, help="Write a new CSV file for inspection")
    p.add_argument(
        "--collect",
        type=Path,
        help="Request PLOS titles again. Requires a new output folder and --cache",
    )
    p.add_argument("--cache", type=Path)
    args = p.parse_args()
    if args.collect:
        if not args.cache:
            p.error("Supply --cache for online requests")
        collect(args.collect, args.cache)
    result = analyze(args.collect or HERE / "screen", args.details)
    print(json.dumps(result, indent=2, sort_keys=True))
    if not args.collect and result != load(ROOT / "validation/closed.json"):
        raise ValueError("Closed catalogue results changed")
