"""Regenerate the distributed outputs offline using only the installed program or a zipapp."""

import argparse
import csv
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"


def run(out, portable=None):
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    tool = (
        [sys.executable, str(portable.resolve())]
        if portable
        else [sys.executable, "-m", "noticetrace"]
    )

    def call(action, name, *args):
        subprocess.run(
            [*tool, action, *map(str, args), "--out", str(out / name)],
            check=True,
            stdout=subprocess.DEVNULL,
        )

    m = EX / "mentions"
    call(
        "mentions",
        "mentions",
        m / "coded.csv",
        "--snapshot",
        m / "lookup.json",
    )
    if (out / "mentions/origins.txt").read_bytes() != (m / "origins.txt").read_bytes():
        raise ValueError("Different coded identifier set")
    for job, counts, snapshot in [
        ("locate", "passages/counts.json", "mentions/lookup.json"),
        ("sections", "sections/masked.json", "digest/follow.json"),
        ("primers", "primers/counts.json", "primers/lookup.json"),
    ]:
        call("locate", job, "--counts", EX / counts, "--snapshot", EX / snapshot)
    p = EX / "passages"
    call(
        "locate",
        "starter",
        "--queries",
        p / "starter_queries.csv",
        "--passages",
        p / "starter_passages.csv",
        "--include-text",
    )
    news = EX / "news"
    call("form", "entry.html", "--example", news / "form.json")
    call("inputs", "entry_inputs", news / "form.json")
    for n in ("74", "334"):
        geom = EX / "pathways" / ("geometry_" + n + ".json")
        call("pdf-links", "pdf_" + n, geom, "--profile", "frontiers")
        call("pdf-links", "pdf_" + n + "_all", geom)
        call(
            "pdf-links",
            "pdf_" + n + "_joined",
            geom,
            "--profile",
            "frontiers",
            "--continuations",
            EX / "pathways" / ("lines_" + n + ".json"),
        )
    call("intake", "digest_input", EX / "digest/observations.json")
    call(
        "desk",
        "digest_checked",
        EX / "digest/follow.json",
        out / "digest_input/items.csv",
        "--events",
        EX / "phrases/events.csv",
    )
    call(
        "phrases",
        "phrases",
        EX / "digest/observations.json",
        EX / "digest/follow.json",
        EX / "phrases/probes.csv",
        "--observed",
        EX / "phrases/observed.json",
    )
    call("desk", "digest", EX / "digest/follow.json", out / "digest_input/items.csv")
    call("desk", "captions", EX / "captions/follow.json", EX / "captions/items.csv")
    call(
        "trace",
        "news",
        news / "follow.json",
        news / "items.csv",
        news / "values.csv",
        "--events",
        news / "events.csv",
    )
    call(
        "trace",
        "climate",
        EX / "editorial/follow.json",
        news / "climate_items.csv",
        news / "climate_values.csv",
        "--events",
        news / "climate_events.csv",
    )
    call(
        "trace",
        "context",
        news / "follow.json",
        news / "context_items.csv",
        news / "values.csv",
        "--events",
        news / "events.csv",
    )
    call("audit", "news_audit", news / "follow.json")
    a = EX / "archive"
    call(
        "trace",
        "timeline",
        news / "follow.json",
        news / "items.csv",
        news / "values.csv",
        "--events",
        news / "events.csv",
        "--history",
        a,
    )
    call("history", "history", a / "manifest.csv", a / "probes.csv", "--observed", a / "counts.csv")
    front = EX / "frontiers"
    for study in ("frontiers", "replication", "challenge"):
        call(
            "jats",
            study + "_xml",
            EX / study / "xml",
            "--targets",
            EX / study / "buttons.csv",
            "--snapshot",
            EX / "identifiers/follow.json",
            "--title-file",
            EX / "pathways/target_titles.csv",
        )
    call(
        "jats",
        "repeated_xml",
        EX / "repeated/xml",
        "--targets",
        EX / "repeated/buttons.csv",
        "--snapshot",
        EX / "pathways/follow.json",
        "--title-file",
        EX / "pathways/target_titles.csv",
    )
    call("audit", "pathways", EX / "pathways/follow.json")
    call("audit", "identifiers", EX / "identifiers/follow.json")
    call("leads", "frontiers_titles", front / "catalogue.csv")
    call("evaluate", "frontiers_scores", front / "follow.json", front / "reference.csv")
    call("audit", "frontiers", front / "follow.json")
    call("audit", "frontiers_exception", front / "title_follow.json")
    title = EX / "titles"
    call(
        "leads",
        "titles",
        title / "catalogue.csv",
        "--inspection",
        title / "inspection.csv",
        "--snapshot",
        title / "follow.json",
        "--for-desk",
        title / "checklist.csv",
    )
    if (out / "titles/proposed_origins.txt").read_bytes() != (title / "origins.txt").read_bytes():
        raise ValueError("Different title-origin list")
    call(
        "desk",
        "checklist",
        title / "follow.json",
        title / "checklist.csv",
        "--events",
        out / "titles/events.csv",
    )
    call("leads", "closed", EX / "cohort/screen/catalogue.csv")
    call(
        "evaluate",
        "residual_scores",
        EX / "abstentions/follow.json",
        EX / "abstentions/evidence.csv",
    )
    call("audit", "title_follow", title / "follow.json")
    for name in ("calendar2024", "may2024", "external", "follow", "candidates"):
        call("audit", name, EX / (name + ".json"))
    call("review", "publisher", EX / "calendar2024.json", EX / "publisher_review.csv")
    call(
        "reconcile",
        "unlinked.csv",
        EX / "calendar2024.json",
        ROOT / "validation/pubmed_calendar.json",
    )
    call("audit", "status_extension", EX / "status_frame/known.json")
    call("audit", "communication_pairs", EX / "communication/pairs.json")
    for folder in ("calendar_discovery", "publisher", "cohort", "communication", "visibility"):
        snap = EX / folder / "follow.json"
        name = "discovery" if folder == "publisher" else folder
        call("audit", name, snap)
        call(
            "evaluate",
            name + "_scores",
            snap,
            EX / folder / ("evidence.csv" if folder == "communication" else "reference.csv"),
        )
    for group in ("publisher/selection", "publisher/additional", "cohort/notices"):
        call("jats", group.replace("/", "_") + "_jats", EX / (group + "_xml"))
    d = EX / "editorial"
    call("origins", "origins.txt", d / "items.csv")
    if (out / "origins.txt").read_text(encoding="utf-8") != (d / "origins.txt").read_text(
        encoding="utf-8"
    ):
        raise ValueError("Different editorial article list")
    call("desk", "desk", d / "follow.json", d / "items.csv", "--events", d / "events.csv")
    raw = json.loads((EX / "calendar2024.json").read_text(encoding="utf-8"))
    with (out / "calendar2024/pairs.csv").open(encoding="utf-8-sig", newline="") as f:
        pairs = list(csv.DictReader(f))
    months = []
    for i in range(1, 13):
        key = f"2024-{i:02}"
        subset = [r for r in pairs if r["date"].startswith(key)]
        notices = sum(r["date"].startswith(key) for r in raw["notices"].values())
        months.append(
            dict(
                month=key,
                notices=notices,
                pairs=len(subset),
                both=sum(r["pair_class"] == "both" for r in subset),
                unpaired=notices - len({r["notice_pmid"] for r in subset}),
            )
        )
    with (out / "months.csv").open("x", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=months[0], lineterminator="\n")
        w.writeheader()
        w.writerows(months)
    print("Output files", sum(p.is_file() for p in out.rglob("*")))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--portable", type=Path, help="Optional path to the standalone Python zipapp")
    a = p.parse_args()
    run(a.out, a.portable)
