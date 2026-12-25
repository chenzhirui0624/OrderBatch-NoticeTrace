# Locating a cited paper in a story

A researcher knows that a source appeared in a story. Which passage should be read first? The `locate` command ranks only the passages supplied for that story. It does not discover citations in arbitrary prose. It uses no service, trained model or assignment key. Keep the original copy and a mapping from passage identifiers to that edition. Two observations on the same URL can have different wording.

## A local exercise

Use a POSIX shell in the source repository. Choose fresh output folders for every command. These identifiers and sentences are artificial. Do not query a service with the starter data.

```sh
export PYTHONPATH="$PWD/src"
python3 -m noticetrace locate --queries examples/passages/starter_queries.csv --passages examples/passages/starter_passages.csv --include-text --out pilot
python3 -m noticetrace locate --counts pilot/counts.json --out reduced
```

Open `pilot/locate.html`. In DEMO1, the river title identifies P01 and the street title P02. A third query has no usable title. In DEMO2, A and B both match “Mountain streams”. There is no unique first choice. The second query in this story has no shared term. The reduced replay has the same ranks. Only the first report embeds the supplied text. Keep it in a private location.

## Whole documents

Use the same shell as in the local exercise. These tiny, invented documents need no web access.

```sh
python3 -m noticetrace locate --queries examples/documents/input.csv --articles examples/documents/html --region story --out html-view --include-text
python3 -m noticetrace locate --jats examples/documents/jats --out xml-view --include-text
```

Use regular UTF-8 files. Inspect `documents.json` for the file receipt, number of paragraphs and counts retained. Document identifiers must be distinct even when compared without case. Numbering starts at P0001. Empty paragraphs are excluded without renumbering subsequent paragraphs.

**HTML.** Save one `<story_id>.html` per identifier in the queries file. The reader expects one article element and, if `--region` is supplied, one div with that class inside it. Use one class token without a dot. A complete saved article can include extraneous paragraphs, especially without a region. Compare the extracted text with the edition you intended. The reader does not run scripts, fetch a URL or infer which sources the journalist used.

**JATS.** Put one unqualified article per .xml file in a directory. Its stem is the story ID. The supported subset has one body, body or section paragraphs and a back/ref-list with explicit DOI fields or links. Use XML without entity declarations or a default namespace. Figures, tables, boxed text, footnotes and supplementary elements inside paragraphs are skipped. A reference with conflicting DOI values is excluded. If the same DOI has incompatible titles, the query has no usable title. No title is inferred. Citation cross-references are stripped before computing scores.

After ranking, the reader checks the file digest again and resolves explicit bibliographic ID references to a unique entry. It does not expand printed ranges or infer missing identifiers. In `xml-view/locate.html` inspect the cited paragraph, then compare the first choice. Follow explicit links first whenever they are available. A disagreement may simply mean that the title words occur elsewhere. No position is selected for the reader. Use `citations.csv` as the item input to `desk` with a corresponding snapshot, or select a smaller set for export. Keep the XML and `documents.json` if you need a repeatable location map. Replaying only the counts reproduces rankings without the XML map. No original paragraphs are embedded unless you request `--include-text`.

To check keyboard navigation, selections and local restoration in both examples, use Node.js with Playwright and a Chromium executable. Run `node validation/document_browser.cjs xml-view html-view "$BROWSER"` after the two example commands. The check uses a temporary offline browser session.

## Inputs and exports

The two CSV files use UTF-8 and unique headers. Preserve line breaks in quoted fields. Additional columns are ignored.

| File | Required columns | Constraint |
| --- | --- | --- |
| `--queries` | `story_id,article_doi,title` | Each story and normalized DOI occur as a pair once. Empty titles remain eligible. |
| `--passages` | `story_id,passage_id,text` | One nonempty passage for each ID within its story. |
| `--counts` | `noticetrace.locate/1` JSON | Replaces both CSVs. Retains the titles, lengths and frequency vectors. |
| `--snapshot` | Saved NoticeTrace discovery snapshot | Optional. Adds notice pairs after ranking. |

Use identical nonempty story sets. IDs are 1–96 ASCII letters, digits, dots, underscores or hyphens, beginning with a letter or digit. Use separate story IDs for separate editions. The program respects IDs and does not merge passages automatically. The reduced input cannot be combined with `--include-text`. Even reduced files disclose identifiers, titles and some information about passage wording. Check permissions and confidentiality before sharing them.

Each search has an entry in `ranked.csv` with the first choice, state and a pipe-separated list per rule. The state is `unique`, `single` (one candidate with a positive match), `tie`, `no_title` or `no_overlap`. In `scores.csv` each passage has its length, score, counts and competition rank for positive scores. Tied passages share a rank. The remaining files are `summary.json`, `origins.txt` (distinct input DOIs), `links.csv`, `counts.json` and the standalone report. A blank notice count means that no snapshot was supplied. A zero records no returned candidate in the supplied snapshot.

In the browser, choose candidates individually after reading the original context. Export `items.csv` to pass those selections to `desk`. The export includes `item_id,article_doi,locator,story_id,passage_id`. Keep `locate-selections.json` to resume against the same report. Selections are never made automatically. Batch comparisons prevent accidental reuse. They do not protect files from access by others.

```sh
python3 -m noticetrace locate --counts examples/sections/masked.json --snapshot examples/digest/follow.json --out ranking
```

After exporting selections from `ranking/locate.html`, replace the placeholder path with the downloaded file.

```sh
python3 -m noticetrace desk examples/digest/follow.json /path/to/items.csv --out selected
```

## Computation

HTML entities are unescaped, text is normalized to NFKC and case-folded, and markup, URLs and DOI strings are removed. The tokenizer counts runs of alphanumerics. Each distinct title term with at least three characters enters the query once. All passage tokens count towards length. The method has no stemming, language dictionary, stop list or use of source order. It has been evaluated here in English only.

For N competing passages, length L, within-story average M, document frequency d and term frequency f, sum the following over title terms present in a passage. For an all-zero collection use M = 1 and yield zero scores.

```text
ln(1 + (N - d + 0.5) / (d + 0.5)) * 2.2 * f / (f + 1.2 * (0.25 + 0.75 * L / M))
```

This is BM25 with k1 = 1.2 and b = 0.75. See [Robertson and Zaragoza](https://doi.org/10.1561/1500000019) and the [positive IDF convention](https://lucene.apache.org/core/9_10_0/core/org/apache/lucene/search/similarities/BM25Similarity.html). The comparison rule counts distinct shared terms. We round BM25 scores to 12 decimals, require a unique positive maximum and retain entire tied groups only where they fit within the first two positions. A two-way tie at the top can yield two suggestions but no first choice. Passage ID order affects display only.

For an in-process calculation the package exposes the same implementation used by the command. The command line and file schema are the main integration points.

```python
from noticetrace.locate import project, rank

features, local_text = project(
    [("S1", "10.5555/demo-river", "Oxygen levels in rivers")],
    [("S1", "A", "Oxygen was measured in rivers."), ("S1", "B", "The sun set.")],
)
decisions, scores, links, summary = rank(features)
assert decisions[0]["bm25_first"] == "A"
```

## Reproduce Figure 6 and Table 4

```sh
python3 validation/passage_check.py --out cases
python3 validation/section_check.py --out cases
python3 validation/primer_check.py --out cases
python3 validation/passage_views.py --out cases
python3 validation/value_check.py
```

- `cases/excerpts.html` joins a previously published assignment to the **completed** ranking. Search F073. Both methods suggest P003. The earlier coding assigns P002, which is in the list. In the primary subset, 204/339 first choices match, 126 lead elsewhere and 9 remain undecided. There are 16 eligible searches for papers with a returned notice. See [plan](passage-plan.txt), [credits](../examples/passages/NOTICE.txt) and [coded mentions](coded-mentions.md).
- `cases/sections.html` attaches the location of a DOI link after scoring the masked sections. Search G018 and inspect the two-term title. First choices give 627/639 matches, 11 others and 1 missing title. Each of 25 queries with a notice matches a linked section. Removing both pilots leaves 616/628. The version retaining headings and all paragraphs is a sensitivity check. See [plan](section-plan.txt), [local code digests](section-lock.txt) and [credits](../examples/sections/NOTICE.txt).
- `cases/primers.html` uses the marked paragraphs of 44 PLOS Biology Primers as a structural reference. Query X002 cites P0003. The first choice is P0007 and the second recovers P0003. Of 406 distinct document and DOI queries, 12 lack an in-scope position. Of 394 eligible queries, 209 first choices reach a marked paragraph, 182 lead elsewhere and 3 are withheld. The first two positions contain a marked paragraph for 294 queries. See the [local plan](primer-plan.txt), [local digest record](primer-lock.txt) and [article credits](../examples/primers/NOTICE.txt).
- Tables S22, S23 and S26 use `passage_strata.csv`, `section_strata.csv` and `primer_strata.csv`. Matched and other are conditional on a declared first choice. Each rate in the paper divides by **all eligible queries**. The uniform expectation sums the fraction of assigned passages within each story. The tie alternative sums expected credit within each positive top group. Lists count positions per query, including revisits to a passage. No time saving is implied.
- Table S24 uses a separate [synthetic design](value-plan.txt). The 4,500 rows and 6,300 comparisons exercise value, timing and co-occurrence rules. These data do not enter the retrieval samples.

All primary predictions can be reproduced from counts without the answer files. The three verification scripts recompute the scores using an alternative implementation, check input order and compare post hoc with the supplied references. The published assignments concern source use. The section labels concern links. The third reference records where an XML citation points. These tests measure different tasks. None checks the factual effect of a correction or the experience of a user.

## Optional reconstruction with original inputs

Download the manual file through the [original data provider](https://doi.org/10.7910/DVN/WNDOFL) under its conditions. The file is number 6050037. Use the original CSV and its tabular export. For the section check, use the exact saved page files and the manifest format in [the digest protocol](digest-plan.md). A later page can differ. Python parsing of the pages requires lxml. Browser parsing requires Playwright and a local Chromium-based browser. These reconstruction steps are separate from standard-library replay.

```sh
python3 validation/passage_input.py manual.csv --tab manual.tab
python3 validation/section_input.py /path/to/original-cache
node validation/section_browser.cjs /path/to/original-cache "$BROWSER" browser-new.json
mkdir -p proof
node validation/locate_browser.cjs out-paper "$BROWSER" proof
```

To collect later title records use `python3 validation/passage_titles.py examples/digest/origins.txt --cache later-cache --out later.json`. This optional command sends bibliographic identifiers to Crossref. Keep later observations separate. Do not upload excerpts, notes or private timelines.

### Publisher XML

The PLOS check covers every record in the saved search for 2025 Primers in PLOS Biology. The earlier two samples were known and the frame size and first record were visible before the local plan was written. No public preregistration is claimed. The plan and scoring module were hashed before the full text was fetched. The locator and a separate lxml implementation recovered the same paragraph features and citation links. The alternatives are two readings of one XML source. They cannot resolve errors in its markup. XML positions were joined after ranking and played no role in parameter selection.

To check a cache of the original XML use `python3 validation/primer_input.py --cache PATH`. For optional later collection, review the [PLOS API display policy](https://api.plos.org/api-display-policy/) and [article terms](../examples/primers/NOTICE.txt) first. Use fresh paths. These last two commands contact PLOS and then project local files with lxml. Compare search results, receipts and source hashes before interpreting any difference. The news excerpt and digest data play no part in extracting XML labels.

```sh
python3 validation/primer_collect.py --cache later-xml --out later-roster.json
python3 validation/primer_input.py --roster later-roster.json --cache later-xml --out later-features
```
