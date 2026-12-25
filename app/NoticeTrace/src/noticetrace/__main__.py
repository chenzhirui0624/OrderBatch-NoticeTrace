"""Console entry point for NoticeTrace."""

import argparse
import csv
import json
import re
from pathlib import Path

from . import __version__
from .audit import FIELDS, audit, changes, summarize
from .batch import calendar_sample
from .collect import collect, collect_pairs
from .compare import COLUMNS, compare, other_updates, seeds_table
from .follow import follow


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def dump(path, data):
    with Path(path).open("x", encoding="utf-8") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2, sort_keys=True)
        stream.write("\n")


def table(path, rows, fields):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for item in rows:
            writer.writerow(
                {
                    key: "'" + val
                    if val.lstrip().startswith(("=", "+", "-", "@"))
                    and not (
                        key
                        in {
                            "notice_minus_item_days",
                            "edition_minus_notice_days",
                            "before",
                            "after",
                            "value",
                        }
                        and re.fullmatch(r"[+-]?[0-9]+(?:\.[0-9]+)?", val)
                    )
                    else val
                    for key, val in item.items()
                }
            )


def export(snapshot, dest):
    from .report import render

    if snapshot["meta"].get("origin") == "article_doi":
        from .evaluate import checked_routes

        checked_routes(snapshot)
    rows, excluded = audit(snapshot)
    stats = summarize(rows, excluded)
    sensitivity, stats["rules"] = compare(snapshot, rows)
    if "seeds" in snapshot:
        seed_rows = seeds_table(snapshot)
        flagged = list(other_updates(snapshot))
        stats["additional_updates"] = len(flagged)
        stats["seeds_without_candidates"] = sum(r["candidate_pairs"] == "0" for r in seed_rows)
    from .flags import FIELDS as FLAG_FIELDS
    from .flags import inspect

    alerts, view, stats["review_flags"] = inspect(snapshot, rows)
    if "seeds" in snapshot:
        sources = {
            (item["article_doi"], item["notice_doi"]): " + ".join(item["via"])
            for item in snapshot["discovery"]
        }
        view = [
            dict(row, _discovered_via=sources[row["article_doi"], row["notice_doi"]])
            for row in view
        ]
    html = render(view, {**snapshot["meta"], **stats}, sensitivity)
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    files = [
        "pairs.csv",
        "excluded.csv",
        "summary.json",
        "report.html",
        "sensitivity.csv",
        "review_flags.csv",
    ]
    if "seeds" in snapshot:
        files += ["seeds.csv", "discovery.csv", "other_updates.csv"]
    if any((dest / name).exists() for name in files):
        raise FileExistsError("Choose a new output directory")
    table(dest / files[0], rows, FIELDS)
    table(dest / files[1], excluded, ["notice_pmid", "notice_doi", "reason"])
    dump(dest / files[2], {**stats, **snapshot["meta"], "version": __version__})
    (dest / files[3]).write_text(html, encoding="utf-8")
    table(dest / files[4], sensitivity, COLUMNS)
    table(dest / "review_flags.csv", alerts, FLAG_FIELDS)
    if "seeds" in snapshot:
        table(
            dest / "seeds.csv",
            seed_rows,
            [
                "article_doi",
                "article_pmid",
                "med_records",
                "cr_usable",
                "med_targets",
                "cr_targets",
                "unresolved_pmids",
                "candidate_pairs",
            ],
        )
        table(
            dest / "other_updates.csv",
            flagged,
            ["article_doi", "target_doi", "update_type", "source", "reason"],
        )
        table(
            dest / "discovery.csv",
            [{**r, "via": ";".join(r["via"])} for r in snapshot["discovery"]],
            ["article_doi", "notice_doi", "via"],
        )
    return stats


def main(argv=None):
    p = argparse.ArgumentParser(description="Audit exact links between articles and corrections.")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="action", required=True)
    for command, help_text in (
        ("collect", "Fetch by Europe PMC first publication date"),
        ("pairs", "Fetch for article_doi,notice_doi CSV"),
    ):
        job = sub.add_parser(command, help=help_text)
        if command == "collect":
            job.add_argument("start", help="YYYY-MM-DD")
            job.add_argument("end", help="YYYY-MM-DD, inclusive")
        else:
            job.add_argument("csv")
            job.add_argument("--label", default="User-supplied DOI pairs")
        job.add_argument(
            "--cache", required=True, help="Use a fresh directory for a new observation"
        )
        job.add_argument("--out", required=True, type=Path, help="New snapshot JSON path")
    job = sub.add_parser("calendar", help="Collect the same day range in every month of a year")
    job.add_argument("year", type=int)
    job.add_argument("--start-day", type=int, default=6)
    job.add_argument("--end-day", type=int, default=7)
    job.add_argument("--cache", required=True)
    job.add_argument("--out", required=True, type=Path)
    job = sub.add_parser(
        "leads", help="Screen journal titles for unverified correction leads offline"
    )
    job.add_argument(
        "--for-desk", help="With --inspection, export supported local links for these items only"
    )
    job.add_argument("--inspection", help="Optional local inspection CSV for title leads")
    job.add_argument("--snapshot", help="Optional follow JSON covering the proposed originals")
    job.add_argument("catalogue", help="CSV with journal,doi,year,title and optional subtitle")
    job.add_argument("--out", required=True, type=Path)
    job = sub.add_parser("follow", help="Find candidate notices from article DOIs")
    job.add_argument("file", help="UTF-8 text with one article DOI per line")
    job.add_argument("--cache", required=True)
    job.add_argument("--out", required=True, type=Path)
    job.add_argument("--label", help="Attribution for a supplied DOI list")
    job = sub.add_parser(
        "origins", help="Extract only the unique DOI keys from an editorial worksheet"
    )
    job.add_argument("items")
    job.add_argument("--out", required=True, type=Path)
    job = sub.add_parser(
        "mentions", help="Compare a coded story sample with DOI anchors and optional lookup results"
    )
    job.add_argument("file", help="CSV with item_id,item_url,identifier,mentioned,linked")
    job.add_argument("--pages", type=Path, help="Optional intake observations.json")
    job.add_argument("--snapshot", type=Path, help="Optional follow JSON covering every coded DOI")
    job.add_argument("--out", type=Path, required=True)
    job = sub.add_parser(
        "locate", help="Order candidate passages within stories using paper titles"
    )
    exclusive = job.add_mutually_exclusive_group(required=True)
    exclusive.add_argument("--queries", type=Path, help="CSV with story_id, article_doi, title")
    exclusive.add_argument(
        "--counts", type=Path, help="Offline projection of passage lengths and term counts"
    )
    exclusive.add_argument(
        "--jats",
        type=Path,
        help="Local JATS directory. Mask citation markers for ranking, then export explicit links separately",
    )
    pool = job.add_mutually_exclusive_group()
    pool.add_argument("--passages", type=Path, help="CSV with story_id, passage_id, text")
    pool.add_argument(
        "--articles", type=Path, help="Local HTML directory with one <story_id>.html per story"
    )
    job.add_argument("--region", default="", help="Optional class of a div within the HTML article")
    job.add_argument(
        "--include-text",
        action="store_true",
        help="Include passage text in the local HTML only. Requires source text",
    )
    job.add_argument(
        "--snapshot", type=Path, help="Optional follow JSON. Adds notice links after scoring"
    )
    job.add_argument("--out", type=Path, required=True)
    job = sub.add_parser("form", help="Create an offline data-entry page for one story")
    job.add_argument(
        "--example", type=Path, help="Offer a validated, non-confidential example JSON"
    )
    job.add_argument("--out", type=Path, required=True)
    job = sub.add_parser(
        "inputs", help="Convert a form JSON to three trace files and an article DOI"
    )
    job.add_argument("entry", type=Path)
    job.add_argument("--out", type=Path, required=True)
    job = sub.add_parser("trace", help="Compare passage values with successive correction notices")
    job.add_argument("snapshot")
    job.add_argument("items")
    job.add_argument("values", help="Pairs, quantity keys, units, prior and revised decimal values")
    job.add_argument("--events", help="Optional local publisher evidence CSV")
    job.add_argument(
        "--history",
        type=Path,
        help="Directory of manifest.csv, probes.csv and counts.csv for this story",
    )
    job.add_argument("--out", required=True, type=Path)
    job = sub.add_parser(
        "history", help="Compare numeric strings, phrases and links across dated HTML copies"
    )
    job.add_argument("manifest", type=Path)
    job.add_argument("probes", type=Path)
    source = job.add_mutually_exclusive_group(required=True)
    source.add_argument("--html", type=Path, help="Directory of verified, UTF-8 HTML files")
    source.add_argument("--observed", type=Path, help="Replay an exported count table")
    job.add_argument("--out", required=True, type=Path)
    job = sub.add_parser("desk", help="Connect citations in stories to candidate notices offline")
    job.add_argument("snapshot")
    job.add_argument("items")
    job.add_argument("--events", help="Local publisher evidence CSV")
    job.add_argument("--out", required=True, type=Path)
    job = sub.add_parser(
        "evaluate", help="Check a follow snapshot against known positive pairs offline"
    )
    job.add_argument("snapshot")
    job.add_argument("references")
    job.add_argument("--out", required=True, type=Path)
    job = sub.add_parser(
        "jats", help="Extract corrected-article DOI pairs from local publisher XML"
    )
    job.add_argument("folder", type=Path)
    job.add_argument(
        "--snapshot",
        type=Path,
        help="Optional follow file to check identifier mappings and route evidence",
    )
    job.add_argument(
        "--title-file",
        type=Path,
        help="Optional CSV of candidate article_doi,title pairs for display and comparison",
    )
    job.add_argument(
        "--targets",
        type=Path,
        help="Optional CSV with observed notice_doi, article_doi, source_url",
    )
    job.add_argument("--out", required=True, type=Path)
    job = sub.add_parser(
        "reconcile", help="Export DOI hints for excluded notices without adding pairs"
    )
    job.add_argument("snapshot")
    job.add_argument("pubmed", help="Projection from validation/pubmed_check.py")
    job.add_argument("--out", required=True, type=Path)
    job = sub.add_parser("anchors", help="Scan a saved HTML page for exact counterpart links")
    job.add_argument("html", type=Path)
    job.add_argument("--page-url", required=True)
    job.add_argument("--target-url", required=True)
    job.add_argument("--target-doi", required=True)
    job.add_argument("--out", required=True, type=Path)
    job = sub.add_parser("review", help="Join coded publisher observations to exact pairs")
    job.add_argument("snapshot")
    job.add_argument("observations")
    job.add_argument("--out", required=True, type=Path)
    job = sub.add_parser("audit", help="Replay a snapshot offline")
    job.add_argument("snapshot")
    job.add_argument("--out", required=True, help="New output directory")
    job = sub.add_parser("diff", help="Compare paired observations offline")
    job.add_argument("before")
    job.add_argument("after")
    job.add_argument("--out", required=True, type=Path)
    job = sub.add_parser(
        "pdf-links", help="Compare printed DOI words and resolver targets in a local PDF projection"
    )
    job.add_argument("projection", type=Path)
    job.add_argument(
        "--continuations",
        type=Path,
        help="Optional matching observations from tools/continuations.py",
    )
    job.add_argument(
        "--profile",
        choices=("frontiers", "all"),
        default="all",
        help="Filter printed words. All rows are retained.",
    )
    job.add_argument("--out", type=Path, required=True)
    job = sub.add_parser(
        "intake", help="Create a DOI worklist from saved article HTML or its local projection"
    )
    job.add_argument(
        "input", type=Path, help="CSV manifest with --html, otherwise an existing intake projection"
    )
    job.add_argument("--html", type=Path, help="Folder of UTF-8 HTML files, processed offline")
    job.add_argument(
        "--hints",
        action="store_true",
        help="Keep DOI-shaped non-resolver paths for comparison in mentions",
    )
    job.add_argument("--region", default="", help="Limit to one article div with this class token")
    job.add_argument(
        "--identity",
        action="store_true",
        help="Require matching Open Graph URL and publication day",
    )
    job.add_argument("--out", required=True, type=Path)
    job = sub.add_parser(
        "phrases", help="Locate original and revised wording in saved article paragraphs"
    )
    job.add_argument("projection", type=Path)
    job.add_argument("snapshot", type=Path)
    job.add_argument("probes", type=Path)
    exclusive = job.add_mutually_exclusive_group(required=True)
    exclusive.add_argument(
        "--html", type=Path, help="Folder of HTML files in the intake projection"
    )
    exclusive.add_argument("--observed", type=Path, help="Replay reduced location evidence")
    job.add_argument("--out", type=Path, required=True)
    args = p.parse_args(argv)
    try:
        if args.action == "locate":
            from .documents import (
                CITATIONS,
                attach_citations,
                citation_map,
                extract_articles,
                extract_jats,
            )
            from .locate import NOTICE, PASSAGE, RANK, material, prepare, rank
            from .locate_report import render as locate_html

            if (
                bool(args.queries) != bool(args.passages or args.articles)
                or (args.counts and args.include_text)
                or (args.region and not args.articles)
            ):
                raise ValueError(
                    "Pair --queries with --passages or --articles. Use --region only for HTML. Reduced counts have no source text."
                )
            sources = []
            if args.counts:
                from .locate_input import restore

                features, display = restore(load(args.counts)), {}
            elif args.articles:
                features, display, sources = extract_articles(
                    args.queries, args.articles, args.region
                )
            elif args.jats:
                features, display, sources = extract_jats(args.jats)
            else:
                features, display = prepare(args.queries, args.passages)
            rows, details, links, stats = rank(
                features, load(args.snapshot) if args.snapshot else None
            )
            report = material(features, display if args.include_text else {}, rows, details, links)
            if args.jats:
                explicit, markers = citation_map(args.jats, sources)
                attach_citations(report, explicit)
                stats = dict(stats, citations=len(explicit), citation_links=markers)
            args.out.mkdir(parents=True, exist_ok=False)
            dump(args.out / "counts.json", features)
            if sources:
                dump(args.out / "documents.json", sources)
            if args.jats:
                table(args.out / "citations.csv", explicit, CITATIONS)
            dump(
                args.out / "summary.json",
                {**stats, "identity": report["identity"], "includes_text": args.include_text},
            )
            table(args.out / "ranked.csv", rows, RANK)
            table(args.out / "scores.csv", details, PASSAGE)
            table(args.out / "links.csv", links, NOTICE)
            (args.out / "origins.txt").write_text(
                "".join(a + "\n" for a in sorted({r["article_doi"] for r in rows})),
                encoding="utf-8",
            )
            (args.out / "locate.html").write_text(locate_html(report), encoding="utf-8")
            return
        if args.action == "phrases":
            from .phrase_view import render as phrase_html
            from .phrases import COLUMNS as PHRASE_FIELDS
            from .phrases import POSITIONS
            from .phrases import check as check_phrases

            obs, rows, spans, stats = check_phrases(
                load(args.projection),
                load(args.snapshot),
                args.probes,
                folder=args.html,
                observed=load(args.observed) if args.observed else None,
            )
            args.out.mkdir(parents=True, exist_ok=False)
            dump(args.out / "locations.json", obs)
            dump(args.out / "summary.json", stats)
            table(args.out / "phrases.csv", rows, PHRASE_FIELDS)
            table(args.out / "spans.csv", spans, POSITIONS)
            (args.out / "phrases.html").write_text(phrase_html(rows, spans), encoding="utf-8")
            return
        if args.action == "pdf-links":
            from .line_breaks import JOIN_FIELDS
            from .pdf_links import LEDGER_FIELDS, RESULT_FIELDS
            from .pdf_review import render as pdf_html
            from .pdf_review import report

            lines = load(args.continuations) if args.continuations else None
            meta, files, rows, details = report(load(args.projection), args.profile, lines)
            args.out.mkdir(parents=True, exist_ok=False)
            table(
                args.out / "words.csv",
                rows,
                (*RESULT_FIELDS, "in_profile", *(JOIN_FIELDS if args.continuations else ())),
            )
            table(
                args.out / "documents.csv",
                files,
                (*LEDGER_FIELDS, "assessable_in_profile", "conflict_in_profile"),
            )
            dump(args.out / "summary.json", meta)
            (args.out / "link_map.html").write_text(pdf_html(meta, details), encoding="utf-8")
            return
        if args.action == "mentions":
            from .desk import KEYS
            from .desk import summary as mention_summary
            from .desk_report import render as mention_desk
            from .mention_report import render as mention_html
            from .mentions import AUDIT, EXTRA, coverage

            rows, items, extras, targets, stats = coverage(
                args.file,
                load(args.pages) if args.pages else None,
                load(args.snapshot) if args.snapshot else None,
            )
            args.out.mkdir(parents=True, exist_ok=False)
            (args.out / "coverage.html").write_text(
                mention_html(rows, targets, stats), encoding="utf-8"
            )
            if targets:
                (args.out / "desk.html").write_text(
                    mention_desk(targets, mention_summary(targets)), encoding="utf-8"
                )
            table(args.out / "mentions.csv", rows, AUDIT)
            table(args.out / "items.csv", items, KEYS)
            table(args.out / "other_links.csv", extras, EXTRA)
            dump(args.out / "summary.json", stats)
            with (args.out / "origins.txt").open("x", encoding="utf-8") as f:
                for key in sorted({x["article_doi"] for x in items}):
                    f.write(key + "\n")
            return
        if args.action == "intake":
            from .desk import KEYS
            from .intake import LINK_FIELDS, PAGE_FIELDS, intake, project

            if not args.html and (args.region or args.identity or args.hints):
                raise ValueError(
                    "Use --region and --identity only with --html. The same applies to --hints."
                )
            data = (
                project(args.input, args.html, args.region, args.identity, args.hints)
                if args.html
                else load(args.input)
            )
            files, items, links, totals = intake(data)
            args.out.mkdir(parents=True, exist_ok=False)
            dump(args.out / "observations.json", data)
            dump(args.out / "summary.json", totals)
            table(args.out / "pages.csv", files, PAGE_FIELDS)
            table(args.out / "items.csv", items, KEYS)
            table(args.out / "links.csv", links, LINK_FIELDS)
            with (args.out / "origins.txt").open("x", encoding="utf-8") as f:
                for d in sorted({r["article_doi"] for r in items}):
                    f.write(d + "\n")
            return
        if args.action == "leads":
            from .leads import ANNOTATIONS, annotate, screen
            from .leads import COLUMNS as TITLE_FIELDS
            from .leads_report import render as title_html

            rows, stats = screen(args.catalogue)
            rows = annotate(rows, args.inspection, load(args.snapshot) if args.snapshot else None)
            from .handoff import BLANK, EVENTS, prepare

            if args.for_desk and not args.inspection:
                raise ValueError("Use --for-desk only with an explicit --inspection file")
            blank, selected = prepare(rows, args.for_desk)
            if args.for_desk:
                stats["local_links_for_desk"] = len(selected)
            html = title_html(rows, stats)
            args.out.mkdir(parents=True, exist_ok=False)
            table(args.out / "title_review.csv", rows, (*TITLE_FIELDS, *ANNOTATIONS))
            table(args.out / "inspection_blank.csv", blank, BLANK)
            keys = sorted({r["article_doi"] for r in blank})
            with (args.out / "proposed_origins.txt").open(
                "x", encoding="utf-8", newline=""
            ) as stream:
                stream.writelines(key + "\n" for key in keys)
            if args.for_desk:
                table(args.out / "events.csv", selected, EVENTS)
            dump(args.out / "summary.json", stats)
            (args.out / "leads.html").write_text(html, encoding="utf-8")
            print(json.dumps(stats, indent=2))
            return
        if args.action == "origins":
            from .desk import origins

            origins(args.items, args.out)
            return
        if args.action == "form":
            from .entry import render as form

            content = form(load(args.example) if args.example else None)
            with args.out.open("x", encoding="utf-8") as f:
                f.write(content)
            return
        if args.action == "inputs":
            from .entry import convert

            convert(load(args.entry), args.out)
            return
        if args.action == "trace":
            from .desk import summary as counts
            from .trace import COLUMNS as TRACE
            from .trace import compare_values
            from .trace_report import render as display

            rows = compare_values(load(args.snapshot), args.items, args.events, args.values)
            stats = counts(rows)
            dated = None
            if args.history:
                from .history import for_story

                dated = for_story(rows, args.history, stats)
            page = display(rows, stats, dated)
            args.out.mkdir(parents=True, exist_ok=False)
            table(args.out / "comparisons.csv", rows, TRACE)
            dump(args.out / "summary.json", stats)
            (args.out / "trace.html").write_text(page, encoding="utf-8")
            print(json.dumps(stats, indent=2))
            return
        if args.action == "history":
            from .history import COUNTS, DELTAS, analyse
            from .history_report import render as history_view

            result = analyse(args.manifest, args.probes, html=args.html, observed=args.observed)
            args.out.mkdir(parents=True, exist_ok=False)
            table(args.out / "counts.csv", result["counts"], COUNTS)
            table(args.out / "transitions.csv", result["transitions"], DELTAS)
            dump(args.out / "history.json", result)
            (args.out / "history.html").write_text(history_view(result), encoding="utf-8")
            return
        if args.action == "desk":
            from .desk import COLUMNS as DESK
            from .desk import queue, sources, summary
            from .desk_report import render

            rows = queue(load(args.snapshot), sources(args.items), args.events)
            stats = summary(rows)
            html = render(rows, stats)
            args.out.mkdir(parents=True, exist_ok=False)
            table(args.out / "queue.csv", rows, DESK)
            dump(args.out / "summary.json", stats)
            (args.out / "desk.html").write_text(html, encoding="utf-8")
            print(json.dumps(stats, indent=2))
            return
        if args.action == "evaluate":
            from .collect import read_pairs
            from .evaluate import COLUMNS as METRICS
            from .evaluate import WORKLOAD, evaluate, workload
            from .score_report import CREDITS, attach
            from .score_report import render as score_html

            snapshot = load(args.snapshot)
            rows, extra, stats = evaluate(snapshot, read_pairs(args.references))
            totals = workload(snapshot, rows, extra)
            rows = attach(rows, args.references)
            html = score_html(rows, stats)
            args.out.mkdir(parents=True, exist_ok=False)
            table(args.out / "reference_results.csv", rows, (*METRICS, *CREDITS))
            (args.out / "comparison.html").write_text(html, encoding="utf-8")
            table(args.out / "workload.csv", totals, WORKLOAD)
            table(args.out / "additional.csv", extra, ["article_doi", "notice_doi", "via"])
            dump(args.out / "summary.json", stats)
            print(json.dumps(stats, indent=2))
            return
        if args.action == "jats":
            from .genres import FIELDS as GENRE_FIELDS
            from .genres import ledger
            from .identifiers import FIELDS as ID_COLUMNS
            from .identifiers import evidence
            from .jats import FIELDS as EVENTS
            from .jats import LOG, extract_directory
            from .targets import FIELDS as TARGET_FIELDS
            from .targets import compare_targets
            from .title_observations import FIELDS as TITLE_COLUMNS
            from .title_observations import check_titles

            log, pairs = extract_directory(args.folder)
            genres = ledger(args.folder, log)
            signals = evidence(args.folder, log, load(args.snapshot) if args.snapshot else None)
            comparisons = compare_targets(genres, pairs, args.targets) if args.targets else None
            cues = check_titles(genres, signals, args.title_file) if args.title_file else []
            args.out.mkdir(parents=True, exist_ok=False)
            table(args.out / "documents.csv", log, LOG)
            table(args.out / "genre_checks.csv", genres, GENRE_FIELDS)
            table(args.out / "relation_ids.csv", signals, ID_COLUMNS)
            if args.title_file:
                table(args.out / "title_checks.csv", cues, TITLE_COLUMNS)
            if comparisons is not None:
                from .target_report import render as evidence_view

                table(args.out / "target_checks.csv", comparisons, TARGET_FIELDS)
                (args.out / "target_checks.html").write_text(
                    evidence_view(genres, comparisons, signals, cues), encoding="utf-8"
                )
            table(args.out / "publisher_pairs.csv", pairs, EVENTS)
            return
        if args.action == "reconcile":
            from .reconcile import candidates

            if args.out.exists():
                p.error("Choose a new output path")
            table(
                args.out,
                list(candidates(load(args.snapshot), load(args.pubmed))),
                [
                    "notice_pmid",
                    "notice_doi",
                    "candidate_article_doi",
                    "via_xml",
                    "via_crossref",
                    "cr_usable",
                    "evidence",
                    "disposition",
                ],
            )
            return
        if args.action == "anchors":
            from .anchors import scan

            dump(
                args.out,
                scan(args.html.read_bytes(), args.page_url, args.target_doi, args.target_url),
            )
            return
        if args.action == "review":
            from .review import publish

            print(json.dumps(publish(load(args.snapshot), args.observations, args.out), indent=2))
            return
        if args.action == "audit":
            print(json.dumps(export(load(args.snapshot), args.out), indent=2))
            return
        if args.out.exists():
            p.error("Choose a new output path")
        if args.action == "diff":
            data = list(changes(load(args.before), load(args.after)))
        elif args.action == "calendar":
            data = calendar_sample(args.year, args.start_day, args.end_day, args.cache)
        elif args.action == "follow":
            data = follow(args.file, args.cache)
            if args.label:
                data["meta"]["query"] = args.label
        elif args.action == "collect":
            data = collect(args.start, args.end, args.cache)
        else:
            data = collect_pairs(args.csv, args.cache, args.label)
        dump(args.out, data)
    except (ValueError, KeyError, RuntimeError, OSError, csv.Error) as error:
        p.error(str(error))


if __name__ == "__main__":
    main()
