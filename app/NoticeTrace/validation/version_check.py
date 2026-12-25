"""Optional reproduction of the D02 source-version comparison from two local PLOS PDFs."""

import argparse
import hashlib
import json
import re
from pathlib import Path


def measure(before, after):
    import pypdf

    results = []
    for i, path in enumerate([before, after], 1):
        book = pypdf.PdfReader(path)
        text = book.pages[0].extract_text()
        if "10.1371/journal.pclm.0000541" not in text:
            raise ValueError("Unexpected article")
        unit, sep, rest = text.partition("Abstract\n")
        body, end, _ = rest.partition("\nIntroduction")
        if not sep or not end or not body.strip():
            raise ValueError("First-page abstract not found")
        body = " ".join(body.split())
        results.append(
            dict(
                supplement=f"10.1371/journal.pclm.0000657.s00{i}",
                file_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                pages=len(book.pages),
                page=1,
                abstract_sha256=hashlib.sha256(body.encode("utf-8")).hexdigest(),
                abstract_characters=len(body),
                percentages=re.findall(r"\b\d+(?:\.\d+)?%", body),
            )
        )
    return dict(
        observation_day_utc="2026-12-22",
        extraction="pypdf " + pypdf.__version__,
        item="D02",
        article_doi="10.1371/journal.pclm.0000541",
        versions=results,
        same_abstract=results[0]["abstract_sha256"] == results[1]["abstract_sha256"],
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("original", type=Path)
    p.add_argument("corrected", type=Path)
    args = p.parse_args()
    facts = measure(args.original, args.corrected)
    expected = json.loads(
        (Path(__file__).resolve().parent / "versions.json").read_text(encoding="utf-8")
    )
    print(json.dumps(facts, indent=2))
    if facts != expected:
        raise ValueError(
            "Different PDF, extraction version or observations. Inspect before comparing."
        )
