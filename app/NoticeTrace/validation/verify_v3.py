"""Offline reconstruction of reference frames, article-only recovery and editorial links."""

import csv
import json
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

from article_cohort import JOURNALS, members, positives
from calendar_inputs import compute
from prepare_reference import old_pairs, targets
from publisher_sample import extract, source

from noticetrace.audit import audit
from noticetrace.desk import queue, sources, summary
from noticetrace.evaluate import evaluate
from noticetrace.flags import inspect
from noticetrace.jats import inspect as read_jats

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"
ACCEPT = {"erratum", "correction", "corrigendum"}


def check(test, why):
    if not test:
        raise ValueError(why)


def read(name):
    return json.loads((EX / name).read_text(encoding="utf-8"))


def frame(folder):
    with (EX / folder / "reference.csv").open(encoding="utf-8", newline="") as f:
        rows = [(r["article_doi"], r["notice_doi"]) for r in csv.DictReader(f)]
    check(rows == sorted(set(rows)), "Invalid reference order or duplicate")
    return set(rows)


def origins(folder):
    keys = (EX / folder / "origins.txt").read_text(encoding="utf-8").splitlines()
    check(keys == sorted(set(keys)), "Unsorted or duplicate article input")
    return set(keys)


def jats(name):
    data = read(name + ".json")
    records = data["observations"] if isinstance(data, dict) else data
    xml = EX / (name + "_xml")
    check(len(list(xml.glob("*.xml"))) == len(records), "Incomplete XML set")
    pairs = set()
    for i, m in enumerate(records, 1):
        raw = (xml / f"{i:03}.xml").read_bytes()
        n = m["notice_doi"]
        check(
            m["status"] == 200 and m["state"] == "included" and len(m["sha256"]) == 64,
            "Check XML response",
        )
        projection = extract(raw, n)
        check(all(m[k] == v for k, v in projection.items()), "Reference extraction changed")
        doc, rows = read_jats(raw)
        check(
            doc["status"] == "included"
            and doc["notice_doi"] == n
            and doc["date_status"] == "exact",
            "Review JATS document",
        )
        check([r["article_doi"] for r in rows] == m["targets"], "Different JATS target")
        for r in rows:
            check(r["notice_date"] == m.get("date", m.get("notice_date")), "Check publication date")
            pairs.add((r["article_doi"], n))
    return pairs


def independent(snapshot, keys):
    """Straight scans of the archived DOI and PMID fields, without saved discovery or library matchers."""
    index = defaultdict(list)
    for p, item in snapshot["med"].items():
        check(p == item["pmid"], "MED primary key mismatch")
        index[(item["doi"] or "").strip().lower()].append(item)
    result = defaultdict(set)
    types, first = {}, {}
    for a in sorted(keys):
        if len(index[a]) == 1:
            for relation in index[a][0]["relations"]:
                k = str(relation["id"])
                if relation["source"] == "MED" and relation["type"] == "Erratum in" and k.isdigit():
                    n = snapshot["med"].get(k, {}).get("doi", "").lower()
                    if n.startswith("10.") and n != a:
                        result[a, n].add("MED")
        record = snapshot["crossref"][a]
        if record["status"] != 200:
            continue
        check(record["DOI"].lower() == a, "Crossref returned a different DOI")
        for i, e in enumerate(record["updated-by"]):
            target = (e["DOI"] or "").lower()
            label = e["type"].lower().strip()
            if not i:
                first[a] = (target, label)
            if label in ACCEPT and target.startswith("10.") and target != a:
                result[a, target].add("Crossref")
                types.setdefault((a, target), set()).add(label)
    return dict(result), types, first


def segment(ref, candidates, articles):
    positives = {p for p in ref if p[0] in articles}
    received = {p for p in candidates if p[0] in articles}
    found = positives & received
    routes = Counter("+".join(sorted(candidates.get(p, []))) or "neither" for p in positives)
    return dict(
        articles=len(articles),
        reference_pairs=len(positives),
        recovered=len(found),
        alerts=len(received),
        papers_flagged=len({a for a, n in received}),
        missed=len(positives - received),
        other=len(received - positives),
        routes=dict(routes),
    )


def inspect_sample(folder):
    keys = origins(folder)
    ref = frame(folder)
    snap = read(folder + "/follow.json")
    check(keys == {r["article_doi"] for r in snap["seeds"]}, "Input and snapshot disagree")
    found, labels, first = independent(snap, keys)
    check(
        found == {(d["article_doi"], d["notice_doi"]): set(d["via"]) for d in snap["discovery"]},
        "Different retrieval paths",
    )
    rows, extra, stats = evaluate(snap, ref)
    first_miss = Counter()
    for row in rows:
        a, n = row["article_doi"], row["notice_doi"]
        known = found.get((a, n), set())
        check(row["route"] == ("+".join(sorted(known)) or "neither"), "Route conflict")
        if row["crossref_usable"] == "1":
            t, k = first.get(a, ("", ""))
            check(
                bool(int(row["cr_literal"])) == ("correction" in labels.get((a, n), set())),
                "Different literal-label result",
            )
            check(
                bool(int(row["cr_first"])) == (t == n and k in ACCEPT),
                "Different first-entry result",
            )
            if row["cr_first"] == "0" and "Crossref" in known:
                first_miss[k] += 1
    rest = set(found) - ref
    check(rest == {(r["article_doi"], r["notice_doi"]) for r in extra}, "Additional cases differ")
    audits = audit(snap)[0]
    flags, display, warning = inspect(snap, audits)
    # Keep the archived v3 output schema, checking that the 0.4 signal did not alter it.
    check(warning["kinds"].pop("cross_index_status") == 0, "New status signal in v3 sample")
    stats["post_hoc_review"] = warning
    stats["first_entry_if_missed"] = dict(first_miss)
    stats["additional_paths"] = dict(Counter("+".join(sorted(found[p])) for p in rest))
    stats["additional_both_directions"] = dict(
        med=sum(
            r["epmc_notice"] == r["epmc_article"] == "match"
            for r in audits
            if (r["article_doi"], r["notice_doi"]) in rest
        ),
        crossref=sum(
            r["pair_class"] == "both" for r in audits if (r["article_doi"], r["notice_doi"]) in rest
        ),
    )
    stats["per_route_total"] = segment(ref, found, keys)
    stats["start_utc"] = snap["meta"]["first_utc"]
    stats["end_utc"] = snap["meta"]["retrieved_utc"]
    return stats, found


def study():
    data = read("publisher/selection.json")
    all_p = targets(data)
    old = old_pairs()
    check(all_p == jats("publisher/selection"), "JATS and publisher pairs differ")
    check(all_p - old == frame("publisher"), "Unexpected overlap exclusion")
    check({a for a, n in all_p - old} == origins("publisher"), "Publisher inputs changed")
    check(
        set(compute(read("calendar2024.json"))) == frame("calendar_discovery"),
        "Calendar pairs differ",
    )
    check(
        {a for a, n in frame("calendar_discovery")} == origins("calendar_discovery"),
        "Calendar inputs changed",
    )
    pub, p = inspect_sample("publisher")
    pub["catalogue"] = dict(Counter(x["journal"] for x in data["catalogue"]))
    pub["excluded_overlaps"] = len(all_p & old)
    pub["by_publisher"] = {}
    for tag, prefix in [("PLOS", "10.1371/"), ("eLife", "10.7554/")]:
        pub["by_publisher"][tag] = segment(
            all_p - old, p, {a for a in origins("publisher") if a.startswith(prefix)}
        )
    post = jats("publisher/additional")
    check(post == set(p) - frame("publisher"), "Post hoc JATS set differs")
    for r in read("publisher/additional.json"):
        check(
            r["targets"] == [r["article_doi"]]
            and r["via"] == ";".join(sorted(p[r["article_doi"], r["notice_doi"]])),
            "Additional evidence mismatch",
        )
    pub["additional_xml_links"] = len(post)
    seq = sorted(frame("publisher"))
    shifted = {
        (a, m) for (a, n), (_, m) in zip(seq, seq[1:] + seq[:1]) if a != m and (a, m) not in all_p
    }
    _, _, control = evaluate(read("publisher/follow.json"), shifted)
    pub["artificial_shift"] = dict(
        pairs=len(shifted), found=control["found"], any_target=control["cr_any_target"]
    )
    cal, c = inspect_sample("calendar_discovery")
    items = EX / "editorial/items.csv"
    rows = sources(items)
    check(
        origins("editorial") == {r["article_doi"] for r in rows}, "Editorial source list mismatch"
    )
    desk = queue(read("editorial/follow.json"), rows, EX / "editorial/events.csv")
    check(
        desk == queue(read("publisher/follow.json"), rows, EX / "editorial/events.csv"),
        "Editorial queue differs from larger replay",
    )
    ed = summary(desk)
    ed["lags"] = {r["item_id"]: r["notice_minus_item_days"] for r in desk}
    return dict(publisher=pub, calendar=cal, editorial=ed)


def cohort():
    articles = read("cohort/articles.json")
    data = read("cohort/notices.json")
    for d in [articles, data]:
        counts = Counter(row["journal"] for row in d["catalogue"])
        check(counts == {r["journal"]: r["total"] for r in d["requests"]}, "Count mismatch")
    for r, m in zip(data["catalogue"], data["observations"]):
        check(source(r) == m["url"] and all(m[k] == v for k, v in r.items()), "Unmatched notice")
    check(len(data["catalogue"]) == len(data["observations"]), "Lost notice")
    keys = members(articles)
    check(keys == origins("cohort"), "Article cohort mismatch")
    all_p = jats("cohort/notices")
    refs = frame("cohort")
    check(
        refs == set(positives(articles, data)) == {p for p in all_p if p[0] in keys},
        "Unexpected reference pair",
    )
    h, d = inspect_sample("cohort")
    h["catalogue_notices"] = len(data["catalogue"])
    h["xml_targets"] = len(all_p)
    prior = (
        {a for a, n in old_pairs()}
        | origins("publisher")
        | origins("editorial")
        | {r["article_doi"] for r in read("follow.json")["seeds"]}
    )
    h["prior_papers"] = len(keys & prior)
    h["overlap_publisher"] = len(refs & frame("publisher"))
    h["overlap_calendar"] = len(refs & frame("calendar_discovery"))
    h["new_only"] = segment(refs, d, keys - prior)
    h["by_title"] = {}
    for j, title in JOURNALS.items():
        members_j = {m["article_doi"] for m in articles["catalogue"] if m["journal"] == j}
        h["by_title"][title] = segment(refs, d, members_j)
    return h


def communication():
    from communication_cases import records

    data = records()
    with (EX / "communication/evidence.csv").open(encoding="utf-8", newline="") as f:
        check(list(csv.DictReader(f)) == data, "Changed communication case provenance")
    refs = frame("communication")
    check(
        len(data) == len(refs) and {(r["article_doi"], r["notice_doi"]) for r in data} == refs,
        "Changed discipline-specific reference",
    )
    check({a for a, n in refs} == origins("communication"), "Different communication inputs")
    check(not (refs & (frame("publisher") | frame("cohort") | old_pairs())), "Unexpected overlap")
    scores, found = inspect_sample("communication")
    known = read("communication/pairs.json")
    follow = read("communication/follow.json")
    check(not known["med"] and not follow["med"], "MED projection changed")
    check(
        set(known["crossref"]) == {v for pair in refs for v in pair}, "Incomplete DOI request set"
    )
    check(
        all(r["status"] == 200 and r["DOI"].lower() == k for k, r in known["crossref"].items()),
        "Crossref observation unavailable",
    )
    for k, r in follow["crossref"].items():
        check(
            all(r[f] == known["crossref"][k][f] for f in ["updated-by", "update-to"]),
            "Inconsistent batch and individual observations",
        )
    rows, excluded = audit(known)
    check(
        not excluded and {(r["article_doi"], r["notice_doi"]) for r in rows} == refs,
        "Different pair frame",
    )
    check(
        {(r["article_doi"], r["notice_doi"]) for r in rows if r["cr_article"] == "match"}
        == set(found),
        "Different forward matches",
    )
    scores["assessed_dois"] = len(known["crossref"])
    scores["reciprocity"] = dict(Counter(r["pair_class"] for r in rows))
    scores["by_title"] = {}
    scores["unique_notices"] = len({n for a, n in refs})
    scores["unique_notices_recovered"] = len({n for a, n in found})
    for journal in sorted({r["journal"] for r in data}):
        papers = {r["article_doi"] for r in data if r["journal"] == journal}
        scores["by_title"][journal] = segment(refs, found, papers)
    counts = Counter(n for a, n in refs)
    singles = {a for a, n in refs if counts[n] == 1}
    scores["single_target_subset"] = segment(refs, found, singles)
    return scores


def residual():
    """Find all five-journal prefix records missed by the catalogue routes, then check their targets."""
    from noticetrace.leads import screen

    catalogue = read("titles/records.json")
    entries = {
        item["DOI"].lower(): item
        for j in catalogue
        if j["group"] == "extension"
        for item in j["records"]
    }
    structured = {
        n
        for n, item in entries.items()
        if any(x["type"].lower() in ACCEPT for x in item.get("update-to", []))
    }
    screened, _ = screen(EX / "titles/catalogue.csv")
    left = [
        (i, r)
        for i, r in enumerate(screened, 1)
        if r["notice_doi"] in entries
        and r["status"] != "lead"
        and r["notice_doi"] not in structured
    ]
    with (EX / "abstentions/observations.csv").open(encoding="utf-8", newline="") as f:
        obs = list(csv.DictReader(f))
    check(len(left) == len(obs), "Residual record count")
    targets = []
    for (i, r), s in zip(left, obs):
        check(
            str(i) == s["position"]
            and s["journal"] == r["journal"]
            and s["rule"] == r["status"]
            and s["notice_doi"] == r["notice_doi"],
            "Wrong residual notice",
        )
        if s["targets"]:
            for j, d in enumerate(s["targets"].split("|"), 1):
                check(d in entries and d != s["notice_doi"], "Unexpected target")
                targets.append(
                    dict(
                        article_doi=d,
                        notice_doi=s["notice_doi"],
                        journal=s["journal"],
                        case_id=f"A{i:03d}-{j}",
                        source_url=s["source_url"],
                    )
                )
    with (EX / "abstentions/evidence.csv").open(encoding="utf-8", newline="") as f:
        check(
            sorted(targets, key=lambda t: (t["article_doi"], t["notice_doi"]))
            == list(csv.DictReader(f)),
            "Changed secondary source list",
        )
    pairs = {(r["article_doi"], r["notice_doi"]) for r in targets}
    check(
        pairs == frame("abstentions") and len(pairs) == len(targets),
        "Repeated or untracked relation",
    )
    check({a for a, n in pairs} == origins("abstentions"), "Different residual origins")
    snap = read("abstentions/follow.json")
    check(
        not snap["med"] and all(r["cr_usable"] for r in snap["seeds"]),
        "Unavailable Crossref or additional MED matches",
    )
    stats, found = inspect_sample("abstentions")
    return dict(
        notices=len(left),
        with_target=sum(bool(r["targets"]) for r in obs),
        pairs=len(pairs),
        targets_also_prefixed=sorted({r["notice_doi"] for r in screened} & {a for a, n in pairs}),
        retrieved=len(set(found) & pairs),
        available=stats["crossref_usable"],
    )


def verify():
    results = study()
    results["cohort"] = cohort()
    results["communication"] = communication()
    from closed_titles import analyze as closed
    from title_check import analyze

    results["titles"] = analyze()
    results["closed"] = closed()
    results["residual"] = residual()
    results["input_sha256"] = {
        p.relative_to(ROOT).as_posix(): sha256(p.read_bytes()).hexdigest()
        for p in sorted(EX.glob("**/*"))
        if p.is_file()
        and p.suffix in {".xml", ".json", ".txt", ".csv"}
        and p.parent != EX
        and p.relative_to(EX).parts[0]
        in {
            "abstentions",
            "calendar_discovery",
            "cohort",
            "communication",
            "editorial",
            "publisher",
            "titles",
        }
    }
    return results


if __name__ == "__main__":
    actual = verify()
    expected = json.loads((ROOT / "validation/expected_v3.json").read_text(encoding="utf-8"))
    check(actual == expected, "Stored results or source hashes differ")
    for name in ("calendar", "publisher", "cohort", "communication"):
        print(name, actual[name]["per_route_total"])
    print("Editorial replay and", len(actual["input_sha256"]), "input digests agree.")
