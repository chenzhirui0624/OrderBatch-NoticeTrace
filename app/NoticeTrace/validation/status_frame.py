"""Sampling procedure for the later status exercise. Offline except when explicitly requested."""

import argparse
import json
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

from noticetrace.collect import doi, search

EX = Path(__file__).resolve().parents[1] / "examples"
GROUPS = {
    "retraction": (
        '(PUB_TYPE:"Retraction Notice" OR PUB_TYPE:"Retraction of Publication")',
        "Retraction of",
    ),
    "concern": ('PUB_TYPE:"Expression of Concern"', "Expression of concern for"),
    "erratum": ('PUB_TYPE:"Published Erratum"', "Erratum for"),
}
DATES = "FIRST_PDATE:[2026-07-01 TO 2026-09-30]"


def load(p):
    return json.loads(p.read_text(encoding="utf8"))


def save(p, d):
    with p.open("x", encoding="utf8") as f:
        f.write(json.dumps(d, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n")


def old():
    files = sorted(EX.glob("**/*follow.json"))
    if len(files) != 16:
        raise ValueError("Expected 16 original snapshots")
    ids = set()
    for f in files:
        ids.update(load(f)["crossref"])
    return ids


def get_pid(row, kind):
    links = {str(q["id"]) for q in row["relations"] if q["source"] == "MED" and q["type"] == kind}
    if len(links) != 1:
        return ""
    x = next(iter(links))
    return x if x.isascii() and x.isdigit() and int(x) > 0 else ""


def catalogues(cache, out):
    for g, (condition, tag) in GROUPS.items():
        dest = out / (g + ".json")
        if dest.exists():
            continue
        log = []
        q = f"SRC:MED AND {condition} AND {DATES}"
        rec = list(search(q, cache, log))
        if not all("2026-07-01" <= r["date"] <= "2026-09-30" for r in rec):
            raise ValueError("Date outside Q3")
        print(g, len(rec), flush=True)
        save(dest, dict(query=q, requests=log, records=rec))


def select(out):
    omit = old()
    records = {k: load(out / (k + ".json"))["records"] for k in GROUPS}
    ids = defaultdict(set)
    for rows in records.values():
        for r in rows:
            ids[doi(r["doi"])].add(r["pmid"])
    plan = {}
    seen = set()
    for g, (_, kind) in GROUPS.items():
        kept = []
        dropped = Counter()
        for r in records[g]:
            n = doi(r["doi"])
            t = get_pid(r, kind)
            if not n:
                dropped["missing_notice_doi"] += 1
            elif not t:
                dropped["target_pmid_not_unique"] += 1
            elif n in omit:
                dropped["earlier_notice"] += 1
            elif len(ids[n]) != 1:
                dropped["ambiguous_doi"] += 1
            elif n in seen:
                dropped["earlier_group"] += 1
            else:
                seen.add(n)
                kept.append(
                    dict(
                        group=g, notice_doi=n, notice_pmid=r["pmid"], article_pmid=t, date=r["date"]
                    )
                )
        kept.sort(key=lambda r: (sha256(r["notice_doi"].encode()).hexdigest(), r["notice_pmid"]))
        plan[g] = dict(
            frame=len(records[g]), exclusions=dict(dropped), eligible=len(kept), selected=kept[:200]
        )
    return plan


def get_articles(plan, cache, out):
    p = out / "targets.json"
    if p.exists():
        return
    log = []
    articles = {}
    ids = sorted({r["article_pmid"] for g in plan.values() for r in g["selected"]})
    for i in range(0, len(ids), 35):
        q = "SRC:MED AND (" + " OR ".join("EXT_ID:" + n for n in ids[i : i + 35]) + ")"
        articles.update({r["pmid"]: r for r in search(q, cache, log)})
    if set(articles) - set(ids):
        raise ValueError("Unexpected PMID")
    save(p, dict(requests=log, records=articles))


def frame(out):
    plan = select(out)
    omit = old()
    articles = load(out / "targets.json")["records"]
    table = []
    summary = {}
    for g, m in plan.items():
        n = 0
        excluded = Counter()
        for v in m["selected"]:
            a = doi(articles.get(v["article_pmid"], {}).get("doi"))
            if not a:
                excluded["missing_article_doi"] += 1
            elif a == v["notice_doi"]:
                excluded["self"] += 1
            elif a in omit:
                excluded["earlier_article"] += 1
            else:
                table.append(dict(**v, article_doi=a))
                n += 1
        summary[g] = dict(m, selected=len(m["selected"]), post_selection=dict(excluded), retained=n)
    return table, summary


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--online", action="store_true")
    p.add_argument("--out", type=Path, default=EX / "status_frame")
    p.add_argument("--cache", type=Path)
    a = p.parse_args()
    if a.online:
        if a.cache is None or a.out.resolve() == (EX / "status_frame").resolve():
            p.error("Use new --out and explicit --cache")
        a.out.mkdir(exist_ok=True, parents=True)
        a.cache.mkdir(exist_ok=True, parents=True)
        catalogues(a.cache, a.out)
        plan = select(a.out)
        print({k: len(x["selected"]) for k, x in plan.items()}, flush=True)
        get_articles(plan, a.cache, a.out)
    print(json.dumps(frame(a.out)[1], indent=2))
