"""Replay the curated subset, dates and alternative DOM observations."""

from collections import Counter
from datetime import date
from hashlib import sha256
from pathlib import Path

from digest_check import run as digest
from verify_v4 import read, require, table

from noticetrace.desk import queue
from noticetrace.intake import intake
from noticetrace.phrases import check

V = Path(__file__).resolve().parent
STORE = V.parent / "examples/phrases"
D = STORE.parent / "digest"


def run():
    _, hits = digest()
    checks = table(STORE / "inspection.csv")
    require(len(checks) == len(hits), "Review sheet is incomplete")
    fields = {"item_id", "article_doi", "notice_doi", "published"}
    for r, h in zip(checks, hits):
        require(
            all(r[k] == h[k] for k in fields)
            and r["page"] == h["item_url"]
            and r["med_day"] == h["med_date"],
            "Wrong page relation",
        )
        require(r["basis"].startswith("https://"), "Unrecognized locator")
    obs, labels, positions, summary = check(
        read(D / "observations.json"),
        read(D / "follow.json"),
        STORE / "probes.csv",
        observed=read(STORE / "observed.json"),
    )
    require(
        obs["observations"] == read(STORE / "browser.json")["observations"],
        "Browser and Python positions differ",
    )
    full = [r for r in checks if len(r["cr_date"]) == 10]
    overlap = [r for r in full if r["med_day"]]
    earlier = [
        r
        for r in checks
        if date.fromisoformat(r["cr_date"] if len(r["cr_date"]) == 10 else r["cr_date"] + "-01")
        > date.fromisoformat(r["published"])
    ]
    events = table(STORE / "events.csv")
    require(
        len(events) == len(hits)
        and all(
            e["notice_date"] == (r["cr_date"] if len(r["cr_date"]) == 10 else "")
            and e["source_url"] == r["basis"]
            and e["article_doi"] == r["article_doi"]
            and e["notice_doi"] == r["notice_doi"]
            for r, e in zip(checks, events)
        ),
        "Crossref date projection",
    )
    work = queue(
        read(D / "follow.json"), intake(read(D / "observations.json"))[1], STORE / "events.csv"
    )
    selected = [r for r in work if r["notice_doi"]]
    require(
        len(selected) == len(hits) and all(r["evidence"] == "both" for r in selected),
        "Evidence join",
    )
    opposite = [
        r["item_id"]
        for r in overlap
        if (r["cr_date"] < r["published"]) != (r["med_day"] < r["published"])
    ]
    return (
        dict(
            orders_differ=opposite,
            desk_dates=dict(Counter(r["date_state"] for r in selected)),
            reviews=len(checks),
            basis=dict(Counter(r["source"] for r in checks)),
            later=len(earlier),
            daily=len(full),
            both_daily=len(overlap),
            different_days=sum(r["med_day"] != r["cr_date"] for r in overlap),
            date_field=dict(Counter(r["cr_field"] for r in checks)),
            captions=[r["item_id"] for r in checks if r["figure_to_check"]],
            phrases=summary,
            paragraphs=sum(x["paragraphs"] for x in obs["observations"]),
            article_pages=len({x["item_url"] for x in labels}),
            receipts=len(read(STORE / "receipts.json")),
            digests={
                p.name: sha256(p.read_bytes()).hexdigest()
                for p in sorted(STORE.glob("*"))
                if not p.name.startswith(".")
            },
        ),
        checks,
        labels,
        positions,
    )


if __name__ == "__main__":
    totals = run()[0]
    require(totals == read(V / "phrase_totals.json"), "Phrase or news inspection data changed")
    print(totals["phrases"])
