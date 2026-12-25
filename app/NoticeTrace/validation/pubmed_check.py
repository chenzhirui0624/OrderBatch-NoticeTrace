"""Check Europe PMC MED links against an independently parsed PubMed XML view.

From the project root:
    python3 validation/pubmed_check.py
    python3 validation/pubmed_check.py --fetch --evidence fresh.json

Offline by default. Live requests are sequential and contain only numeric PMIDs.
Only PMID links, DOI fields and request provenance are retained. Both services
draw on PubMed. This checks transcription and linkage, not factual accuracy.
DOI hints in RefSource text are recorded separately for manual inspection.
They never enter the record DOI or contribute a PMID link.
"""

import argparse
import json
import re
import time
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
ENDPOINT = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?"
TERMS = {"Erratum for": "ErratumFor", "Erratum in": "ErratumIn"}


def pmid(value):
    value = str(value)
    if not re.fullmatch(r"[1-9][0-9]*", value):
        raise ValueError("Expected a positive numeric PMID")
    return value


def med_view(snapshot):
    records = {}
    for group in ("notices", "articles"):
        for key, item in snapshot[group].items():
            if pmid(item["pmid"]) != key:
                raise ValueError("Inconsistent MED record identifier")
            view = {"doi": item.get("doi") or ""}
            for label, tag in TERMS.items():
                view[tag] = sorted(
                    {
                        pmid(link["id"])
                        for link in item["relations"]
                        if link["source"] == "MED"
                        and link["type"] == label
                        and str(link["id"]).isdigit()
                    }
                )
            if key in records and records[key] != view:
                raise ValueError("Conflicting MED projections for one PMID")
            records[key] = view
    if not records:
        raise ValueError("Empty sample")
    return records


def xml_view(raw):
    root = ET.fromstring(raw)
    if root.tag != "PubmedArticleSet" or root.find("ERROR") is not None:
        raise ValueError("Unexpected PubMed response")
    records = {}
    for item in root.findall("PubmedArticle"):
        key = pmid(item.findtext("MedlineCitation/PMID"))
        if key in records:
            raise ValueError("Duplicate PubMed article")
        ids = item.findall("PubmedData/ArticleIdList/ArticleId[@IdType='doi']")
        view = {"doi": sorted({e.text.strip() for e in ids if e.text and e.text.strip()})}
        refs = item.findall("MedlineCitation/CommentsCorrectionsList/CommentsCorrections")
        for tag in TERMS.values():
            view[tag] = sorted(
                {
                    pmid(ref.findtext("PMID"))
                    for ref in refs
                    if ref.get("RefType") == tag and ref.findtext("PMID")
                }
            )
            unresolved = [
                ref for ref in refs if ref.get("RefType") == tag and not ref.findtext("PMID")
            ]
            if unresolved:
                view[tag + "_without_pmid"] = [
                    {
                        "doi_hints": re.findall(
                            r"\b10\.[0-9]{4,9}/[^\s,]+", ref.findtext("RefSource") or ""
                        )
                    }
                    for ref in unresolved
                ]
        records[key] = view
    return records


def query(ids):
    return ENDPOINT + urlencode(
        {"db": "pubmed", "retmode": "xml", "id": ",".join(ids), "tool": "NoticeTrace"}
    )


def fetch(med):
    ids = sorted(med)
    records, requests = {}, []
    for start in range(0, len(ids), 75):
        batch = ids[start : start + 75]
        url = query(batch)
        req = Request(url, headers={"User-Agent": "NoticeTrace/0.5.0 (metadata validation)"})
        for attempt in range(3):
            time.sleep(1 if attempt == 0 else 2 ** (attempt + 1))
            try:
                with urlopen(req, timeout=60) as reply:
                    raw = reply.read()
                break
            except OSError as exc:
                if attempt == 2 or (
                    isinstance(exc, HTTPError) and exc.code not in (408, 429, 500, 502, 503, 504)
                ):
                    raise
                if isinstance(exc, HTTPError):
                    retry = exc.headers.get("Retry-After", "")
                    if retry.isdigit():
                        time.sleep(int(retry))
        stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        items = xml_view(raw)
        if set(items) != set(batch):
            raise ValueError("Incomplete or unexpected PubMed batch. No comparison saved.")
        records.update(items)
        requests.append(
            {
                "url": url,
                "retrieved_utc": stamp,
                "sha256": sha256(raw).hexdigest(),
                "n_records": len(items),
            }
        )
    return {"requests": requests, "records": records}


def compare(snapshot, med, pub):
    if set(med) != set(pub):
        raise ValueError("MED and PubMed PMID universes differ")
    notices = set(snapshot["notices"])
    targets = set(snapshot["articles"])
    pairs = {(notice, target) for notice in notices for target in med[notice]["ErratumFor"]}
    if {target for _, target in pairs} != targets:
        raise ValueError("Expected one MED article record per distinct linked target")
    doi_counts = Counter()
    for key in med:
        a = med[key]["doi"].strip().lower()
        b = {v.strip().lower() for v in pub[key]["doi"]}
        if not a or not b:
            doi_counts["missing_either"] += 1
        elif b == {a}:
            doi_counts["singleton_match"] += 1
        else:
            doi_counts["different_or_multiple"] += 1
    return {
        "records": len(med),
        "notices": len(notices),
        "targets": len(targets),
        "med_unique_pairs": len(pairs),
        "med_notices_without_pmid_link": sorted(n for n in notices if not med[n]["ErratumFor"]),
        "pubmed_notices_without_pmid_link": sorted(n for n in notices if not pub[n]["ErratumFor"]),
        "pubmed_relationships_without_pmid": {
            tag: sum(len(row.get(tag + "_without_pmid", [])) for row in pub.values())
            for tag in TERMS.values()
        },
        "med_pairs_with_med_reverse": sum(n in med[t]["ErratumIn"] for n, t in pairs),
        "med_pairs_with_pubmed_forward": sum(t in pub[n]["ErratumFor"] for n, t in pairs),
        "med_pairs_with_pubmed_reverse": sum(n in pub[t]["ErratumIn"] for n, t in pairs),
        "med_pairs_with_both_pubmed_links": sum(
            t in pub[n]["ErratumFor"] and n in pub[t]["ErratumIn"] for n, t in pairs
        ),
        "doi_comparison": dict(doi_counts),
        "link_set_disagreements": {
            tag: sorted(key for key in med if med[key][tag] != pub[key][tag])
            for tag in TERMS.values()
        },
        "all_target_med_reverse_links": sum(len(med[t]["ErratumIn"]) for t in targets),
        "all_target_pubmed_reverse_links": sum(len(pub[t]["ErratumIn"]) for t in targets),
    }


def evaluate(snapshot, evidence):
    med = med_view(snapshot)
    summary = compare(snapshot, med, evidence["records"])
    ids = sorted(med)
    expected_urls = [query(ids[i : i + 75]) for i in range(0, len(ids), 75)]
    if [r["url"] for r in evidence["requests"]] != expected_urls:
        raise ValueError("Requested PMIDs do not match the sample")

    def digest(rows):
        data = json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()
        return sha256(data).hexdigest()

    return {
        **evidence,
        "med_projection_sha256": digest(med),
        "pubmed_projection_sha256": digest(evidence["records"]),
        "summary": summary,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, default=HERE.parent / "examples/may2024.json")
    parser.add_argument("--evidence", type=Path, default=HERE / "pubmed_check.json")
    parser.add_argument("--fetch", action="store_true", help="Create a new XML projection online")
    args = parser.parse_args()
    snapshot = json.loads(args.snapshot.read_text(encoding="utf-8"))
    if args.fetch:
        if args.evidence.exists():
            parser.error("Select a new --evidence path to preserve the previous check")
        result = evaluate(snapshot, fetch(med_view(snapshot)))
        with args.evidence.open("x", encoding="utf-8") as out:
            json.dump(result, out, sort_keys=True, indent=2)
            out.write("\n")
    else:
        saved = json.loads(args.evidence.read_text(encoding="utf-8"))
        result = evaluate(snapshot, saved)
        if saved != result:
            raise ValueError("MED projection or comparison differs from saved check")
    print(json.dumps(result["summary"], sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
