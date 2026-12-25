"""Optional PLOS search and XML collection. Keep the original XML in a private cache."""

import argparse
import json
from pathlib import Path
from urllib.parse import urlencode

from publisher_sample import fetch

Q = 'doc_type:full AND journal:"PLOS Biology" AND article_type:"Primer" AND publication_date:[2025-01-01T00:00:00Z TO 2025-12-31T23:59:59Z]'
SEARCH = "https://api.plos.org/search?" + urlencode(
    dict(q=Q, fl="id,journal,article_type,publication_date", rows=1000, wt="json", sort="id asc")
)


def address(doi):
    return "https://journals.plos.org/plosbiology/article/file?id=" + doi + "&type=manuscript"


def collect(cache):
    cache.mkdir(parents=True, exist_ok=True)
    body, meta = fetch(SEARCH, cache)
    index = json.loads(body)["response"]
    if (
        len(index["docs"]) != index["numFound"]
        or len({r["id"] for r in index["docs"]}) != index["numFound"]
    ):
        raise ValueError("Incomplete or duplicated search frame")
    pages = []
    for i, record in enumerate(index["docs"], 1):
        k = record["id"]
        if (
            record["article_type"] != "Primer"
            or record["journal"] != "PLOS Biology"
            or not record["publication_date"].startswith("2025-")
            or not k.startswith("10.1371/journal.pbio.")
        ):
            raise ValueError("Unexpected search result")
        _, receipt = fetch(address(k), cache)
        pages.append(
            dict(
                story_id=f"J{i:03}",
                document_doi=k,
                date=record["publication_date"][:10],
                receipt=receipt,
            )
        )
        print(pages[-1]["story_id"], receipt["status"], flush=True)
        if receipt["status"] in (401, 403, 429):
            raise RuntimeError("Publisher access unavailable")
    return dict(query=meta, pages=pages)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cache", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    result = collect(args.cache)
    with args.out.open("x", encoding="utf-8") as out:
        json.dump(result, out, indent=2, sort_keys=True)
        out.write("\n")
