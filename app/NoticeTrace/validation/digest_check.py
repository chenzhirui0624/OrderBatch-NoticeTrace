"""Check the news-first worklist against the sitemap ledger and an offline DOM."""

import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path

from digest_collect import OUT, PROBE, eligible
from digest_inputs import manifest
from verify_v4 import read, require, table, write

from noticetrace.desk import queue, sources, summary
from noticetrace.intake import intake
from noticetrace.pdf_links import resolver

REF = Path(__file__).with_name("digest_totals.json")
EX = OUT.parent


def previous():
    files = sorted(p for p in EX.glob("*/follow.json") if p.parent != OUT)
    files += [EX / "frontiers/title_follow.json", EX / "follow.json"]
    return {
        p.relative_to(EX).as_posix(): {s["article_doi"] for s in read(p)["seeds"]} for p in files
    }


def hist(rows, name):
    return dict(Counter(str(x[name]) for x in rows))


def work(pages, items, rows, seeds):
    inputs = {r["article_doi"] for r in items}
    selected = [r for r in rows if r["item_id"] in {t["item_id"] for t in items}]
    notices = [r for r in selected if r["notice_doi"]]
    hits = Counter(x["item_id"] for x in notices)
    mult = {
        doi: len({r["notice_doi"] for r in notices if r["article_doi"] == doi}) for doi in inputs
    }
    return dict(
        pages=len(pages),
        without_items=len({p["item_url"] for p in pages} - {i["item_url"] for i in items}),
        items=len(items),
        articles=len(inputs),
        no_alert=len(items) - len(hits),
        med_matches=hist([s for s in seeds if s["article_doi"] in inputs], "med_matches"),
        unavailable_crossref=sum(not s["cr_usable"] for s in seeds if s["article_doi"] in inputs),
        pages_alerted=len({r["item_url"] for r in notices}),
        items_alerted=len(hits),
        articles_alerted=sum(x > 0 for x in mult.values()),
        notices_per_article=dict(Counter(str(n) for n in mult.values())),
        pairs=len({(r["article_doi"], r["notice_doi"]) for r in notices}),
        notice_dois=len({r["notice_doi"] for r in notices}),
        hits=len(notices),
        routes=hist(notices, "route"),
        med_dates=hist(notices, "date_state"),
        other_types=hist([r for r in selected if r["other_types"]], "other_types"),
    )


def run():
    frame = read(OUT / "frame.json")
    sm = frame["sitemaps"]
    roster = [u for m in sm for u in m["matched"]]
    require(
        all(map(eligible, roster)) and sorted(set(roster)) == frame["selected"], "URL selection"
    )
    require(sum(p["listed"] for p in sm) == frame["all_listed"], "Sitemap counts")
    require(all(p["receipts"][-1]["status"] == 200 for p in sm), "Missing sitemap")
    require(table(OUT / "manifest.csv") == list(manifest()), "Manifest")
    projection = read(OUT / "observations.json")
    pages, items, links, stats = intake(projection)
    ledger = read(OUT / "ledger.json")
    browser = read(OUT / "browser.json")["rows"]
    require(len(browser) == len(pages) == len(ledger) == len(frame["selected"]), "Page count")
    status = Counter()
    for b, p, o, r in zip(browser, pages, projection["pages"], ledger):
        require(b["id"] == p["page_id"] == r["id"], "DOM page")
        last = r["receipts"][-1]
        status[str(last["status"])] += 1
        if b.get("unavailable"):
            require(last["status"] != 200 and p["status"] != "included", "Missing request")
            continue
        require(last["sha256"] == p["sha256"] == b["sha256"], "Capture changed")
        require(
            all(o[k] == b[k] for k in ["dates", "urls", "articles", "regions"]),
            "Different page identity or scope",
        )
        raw = [resolver(a) for a in b["links"]]
        require(raw == o["links"] and all(raw), "Different ordered links")
    snapshot = read(OUT / "follow.json")
    seeds = snapshot["seeds"]
    origins = sorted({i["article_doi"] for i in items})
    require(
        origins
        == [s["article_doi"] for s in seeds]
        == (OUT / "origins.txt").read_text().splitlines(),
        "Seeds",
    )
    rows = queue(snapshot, items)
    old = previous()
    overlap = {k: sorted(set(origins) & v) for k, v in old.items() if set(origins) & v}
    seen = set().union(*old.values())
    fresh = [r for r in items if r["item_url"] != PROBE]
    rest = [r for r in pages if r["item_url"] != PROBE]
    caption = EX / "captions"
    alt = queue(read(caption / "follow.json"), sources(caption / "items.csv"))
    obs = read(caption / "observation.json")
    require(
        len(alt) == 1
        and alt[0]["item_url"] == obs["news_url"]
        and alt[0]["article_doi"] == obs["article"],
        "Caption origin",
    )
    totals = dict(
        sitemaps=len(sm),
        locations=frame["all_listed"],
        duplicate_urls=frame["repeated"],
        matched=len(roster),
        attempts=sum(len(r["receipts"]) for r in ledger),
        last_status=dict(status),
        dom_pages=len(browser),
        dom_links=sum(len(x.get("links", [])) for x in browser),
        repeated_links=len(links) - len(items),
        repeat_across_pages=len(items) - len(origins),
        intake=stats,
        all=work(pages, items, rows, seeds),
        without_pilot_page=work(rest, fresh, rows, seeds),
        without_pilot_and_prior=work(
            rest, [r for r in fresh if r["article_doi"] not in seen], rows, seeds
        ),
        without_prior=work(pages, [r for r in items if r["article_doi"] not in seen], rows, seeds),
        queue=summary(rows),
        overlap=overlap,
        cr_records=hist(snapshot["crossref"].values(), "status"),
        captions=dict(
            evidence=alt[0]["evidence"], notes=alt[0]["lookup_notes"], other=alt[0]["other_types"]
        ),
        digests={
            p.relative_to(EX).as_posix(): sha256(p.read_bytes()).hexdigest()
            for g in [OUT, caption]
            for p in sorted(g.glob("*"))
            if p.is_file() and not p.name.startswith(".")
        },
    )
    hits = [dict(page_id=x["item_id"].split("-")[0], **x) for x in rows if x["notice_doi"]]
    return totals, hits


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--rows", type=Path)
    a = args.parse_args()
    totals, hits = run()
    require(totals == read(REF), "Digest results changed")
    if a.rows:
        write(a.rows, hits)
    print(totals["all"])
