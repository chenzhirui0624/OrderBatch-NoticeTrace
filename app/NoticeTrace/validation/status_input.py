"""Re-extract status evidence. A single PubMed XML query requires --online.
Usage and separate access requirements are in docs/status.md.
"""

import argparse
import json
import time
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

from pubmed_check import query

from noticetrace.audit import audit
from noticetrace.collect import doi, now
from noticetrace.flags import inspect

EX = Path(__file__).resolve().parents[1] / "examples"
SOURCE = EX / "visibility/follow.json"


def load(f):
    return json.loads(f.read_text(encoding="utf-8"))


def project_types(snapshot, pairs, folder):
    """Keep publication types for notice PMIDs with unique DOI assignments, never abstracts."""
    wanted = {r["notice_pmid"] for r in pairs if r["notice_pmid"]}
    rec = {}
    seen = defaultdict(set)
    for idx, meta in enumerate(snapshot["requests"]):
        key = sha256(meta["url"].encode()).hexdigest()
        packet = load(folder / (key + ".json"))
        if packet["url"] != meta["url"] or packet["sha256"] != meta["sha256"]:
            raise ValueError("Wrong cache response for request " + str(idx))
        for item in packet["data"]["resultList"]["result"]:
            n = str(item["id"])
            if n not in wanted or item.get("source") != "MED":
                continue
            if doi(item.get("doi")) != doi(snapshot["med"][n].get("doi")):
                raise ValueError("Unexpected notice identifier")
            labels = sorted(set(item.get("pubTypeList", {}).get("pubType", [])))
            if rec.setdefault(n, labels) != labels:
                raise ValueError("Conflicting type projections for PMID " + n)
            seen[n].add(idx)
    if set(rec) != wanted:
        raise ValueError("Incomplete MED projection")
    return {n: dict(types=t, requests=sorted(seen[n])) for n, t in rec.items()}


def pubmed_xml(raw):
    doc = ET.fromstring(raw)
    data = {}
    for item in doc.findall("PubmedArticle"):
        k = item.findtext("MedlineCitation/PMID")
        if not k or not k.isdigit() or k in data:
            raise ValueError("Bad PMID in response")
        t = item.findall("MedlineCitation/Article/PublicationTypeList/PublicationType")
        ids = item.findall("PubmedData/ArticleIdList/ArticleId[@IdType='doi']")
        links = item.findall("MedlineCitation/CommentsCorrectionsList/CommentsCorrections")
        data[k] = dict(
            doi=sorted({doi(x.text) for x in ids if doi(x.text)}),
            types=sorted({x.text for x in t if x.text}),
            relations=sorted(
                [[x.get("RefType"), x.findtext("PMID")] for x in links if x.findtext("PMID")]
            ),
        )
    return data


def fetch_pubmed(pairs):
    members = sorted({r[side + "_pmid"] for r in pairs for side in ("article", "notice")})
    if len(members) > 75 or not members or not all(k.isdigit() for k in members):
        raise ValueError("Expected paired identifiers for a single query")
    url = query(members)
    req = Request(url, headers={"User-Agent": "NoticeTrace/0.5.0 (metadata validation)"})
    time.sleep(1.0)
    with urlopen(req, timeout=60) as response:
        raw = response.read()
    t = now()
    data = pubmed_xml(raw)
    if set(data) != set(members):
        raise ValueError("Unexpected PubMed coverage")
    return dict(url=url, retrieved_utc=t, sha256=sha256(raw).hexdigest(), records=data)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--med-cache", type=Path, help="Local original Europe PMC GET cache")
    p.add_argument(
        "--online", action="store_true", help="Contact NCBI with the selected public PMIDs"
    )
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    if not (args.online or args.med_cache):
        p.error("Choose --med-cache or --online")
    args.out.mkdir(exist_ok=True, parents=True)
    snapshot = load(SOURCE)
    pairs = inspect(snapshot, audit(snapshot)[0])[1]
    selected = [r for r in pairs if "cross_index_status" in r["_flags"].split()]
    if len(selected) != 25:
        raise ValueError("Unexpected audit population")

    def save(name, data):
        with (args.out / name).open("x", encoding="utf-8") as f:
            f.write(json.dumps(data, ensure_ascii=False, sort_keys=True, indent=1) + "\n")
        print(name, len(data.get("records", data)))

    if args.med_cache:
        save("med_types.json", project_types(snapshot, pairs, args.med_cache))
    if args.online:
        save("pubmed.json", fetch_pubmed(selected))


if __name__ == "__main__":
    main()
