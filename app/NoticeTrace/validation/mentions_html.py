"""Optional parser comparison on locally held news pages (lxml 6.1.1).

The distributed example uses published coding only. This optional utility operates on bytes the
reader is permitted to retain. It never fetches pages or follows an anchor.
Use --self-test to run a synthetic parser fixture without source pages.
"""

import argparse
import json
import re
from collections import Counter
from hashlib import sha256
from pathlib import Path
from urllib.parse import unquote, urlsplit

from lxml import html
from mentions_input import require

from noticetrace.collect import doi
from noticetrace.intake import Article
from noticetrace.pdf_links import resolver


def loose(links):
    """Use the path extraction from the first inspection, with shared DOI normalization."""
    result = []
    for key in links:
        try:
            parts = urlsplit(key.strip())
        except ValueError:
            continue
        if parts.scheme not in ("https", "http") or not parts.hostname or resolver(key):
            continue
        match = re.search(r"/(10\.\d{4,9}/[^?#\s]+)", unquote(parts.path), re.I)
        if match and doi(match[1]):
            result.append([parts.hostname, doi(match[1])])
    return result


def measure(raw):
    """Separate HTML parsers, same normalizer. Only the projected fields are returned."""
    body = raw.decode("utf-8-sig")
    parser = Article("", True)
    parser.feed(body)
    parser.close()
    tree = html.fromstring(body, parser=html.HTMLParser(no_network=True))
    site = tree.xpath("//a/@href")
    article = tree.xpath("//article//a/@href")

    def direct(links):
        return [resolver(k.strip()) for k in links if resolver(k.strip())]

    return dict(
        sha256=sha256(raw).hexdigest(),
        **parser.info,
        canonical=tree.xpath("//link[@rel='canonical']/@href"),
        article_count=len(tree.xpath("//article")),
        anchors=len(site),
        article_anchors=len(article),
        whole=direct(site),
        lxml_links=direct(article),
        other_paths=loose(site),
        article_other=loose(article),
    )


def compare(folder, entries):
    counts = Counter()
    for page in entries:
        key = page["page_id"]
        require(
            re.fullmatch(r"PS[0-9]{2}", key) and page["file"] == key + ".html",
            "Expected an original manifest filename",
        )
        if page["status"] != "parsed":
            counts["no_comparable_original"] += 1
            continue
        path = folder / page["file"]
        if not path.is_file():
            counts["not_supplied"] += 1
            continue
        require(path.stat().st_size < 5000000, "Page exceeds original size limit")
        values = measure(path.read_bytes())
        if values["sha256"] != page["sha256"]:
            counts["different_bytes"] += 1
        else:
            for k in ("sha256", "articles", "regions", "urls", "dates", "links"):
                require(values[k] == page[k], key + " disagrees in " + k)
            for k in (
                "anchors",
                "article_anchors",
                "article_count",
                "canonical",
                "whole",
                "lxml_links",
                "other_paths",
            ):
                require(values[k] == page["receipt"][k], key + " disagrees in " + k)
            require(
                values["article_other"] == page["path_hints"], key + " original DOI paths differ"
            )
            counts["identical_bytes_and_first_projection"] += 1
        if values["articles"] != 1 or values["article_count"] != 1:
            counts["outside_single_scope"] += 1
        elif (
            values["links"] == values["lxml_links"]
            and values["path_hints"] == values["article_other"]
        ):
            counts["current_parsers_agree"] += 1
        else:
            counts["current_parsers_differ"] += 1
    return dict(counts)


def self_test():
    from tempfile import TemporaryDirectory

    raw = b'<a href="https://doi.org/10.1234/Outside"></a><article><a href="https://a.example/p/10.1234/B/?x=1"></a><a href="https://doi.org/10.1234/Study#ref"></a></article>'
    observed = measure(raw)
    require(observed["links"] == observed["lxml_links"] == ["10.1234/study"], "Direct links")
    require(
        observed["article_other"] == observed["path_hints"] == [["a.example", "10.1234/b/"]],
        "Path hints",
    )
    require(len(observed["whole"]) == 2 and observed["article_count"] == 1, "Scope")
    entry = dict(page_id="PS01", file="PS01.html", status="parsed", receipt=observed, **observed)
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        require(compare(folder, [entry]) == {"not_supplied": 1}, "Missing file")
        test = folder / entry["file"]
        test.write_bytes(raw)
        require(
            compare(folder, [entry])
            == {"identical_bytes_and_first_projection": 1, "current_parsers_agree": 1},
            "Projection comparison",
        )
        test.write_bytes(raw + b" ")
        require(
            compare(folder, [entry]) == {"different_bytes": 1, "current_parsers_agree": 1},
            "Later observations must remain separate",
        )
    print("Synthetic parser fixture passed. No observations were added.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    option = parser.add_mutually_exclusive_group(required=True)
    option.add_argument("--html", type=Path)
    option.add_argument("--self-test", action="store_true")
    parser.add_argument("--manifest", type=Path, help="Your own compatible page observation file")
    args = parser.parse_args()
    if args.self_test:
        self_test()
    else:
        if not args.html.is_dir():
            parser.error("Choose a directory of lawfully retained HTML files")
        if not args.manifest:
            parser.error("Supply a compatible local observation file with --manifest")
        frame = json.loads(args.manifest.read_text(encoding="utf-8"))
        print(json.dumps(compare(args.html, frame["pages"]), sort_keys=True))
