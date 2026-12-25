# NoticeTrace 0.5.0

**Which part of a news story does a journal correction affect?** A paper can have several notices. One may revise a calculation and another may change an attribution. NoticeTrace connects uses of the source to the individual notices, records how each link was discovered and lets an editor keep separate local decisions. The software can also expose conflicting targets across a journal’s metadata, page buttons and PDFs.

This is the release candidate for *NoticeTrace links scholarly corrections to passages in science news*. All examples are local. A browser displays self-contained English and Chinese reports. Only explicit online collection or validation steps send identifiers to Crossref, Europe PMC or NCBI. The program does not infer the meaning of the story, act as a complete status service or decide whether text needs an amendment.

## Try a published case in one minute

Use Python 3.9 or later from the root of this repository. The core needs only the standard library. Run the following commands in a POSIX shell, using a fresh output path.

```sh
export PYTHONPATH="$PWD/src"
python3 -m noticetrace trace examples/news/follow.json examples/news/items.csv examples/news/values.csv --events examples/news/events.csv --history examples/archive --out worked
```

Open **worked/trace.html** in a browser and select **L02** and the notice ending **144552**. The estimate in that edition matches the earlier quantity, while the selected reference amount in L01 matches the later one in a different notice. The 17 dated copies show what can be observed between editions. The date on the page is earlier than the second notice. Save the worksheet before closing. A downloaded JSON can be restored for the same batch. CSV is for analysis.

PowerShell users can set `$env:PYTHONPATH = "$PWD\src"` and substitute `py` for `python3`. To install the console command in a virtual environment use `python3 -m pip install .`. Building from source needs setuptools and wheel. The binary wheel installs offline with `python3 -m pip install --no-index --no-deps path/to/noticetrace-0.5.0-py3-none-any.whl`. After installation the command `noticetrace` is equivalent to `python3 -m noticetrace`.

## Find passages for a cited paper

Use the same environment as above. Try the artificial two-story example first.

```sh
python3 -m noticetrace locate --queries examples/passages/starter_queries.csv --passages examples/passages/starter_passages.csv --include-text --out first
```

Open **first/locate.html**. In DEMO2 the river source has two equally ranked passages. Mark either or both after review. Export the selected IDs as a CSV or save progress as JSON. No passage is selected automatically. Omit `--include-text` to keep prose out of the report. See the [walkthrough and Python example](docs/passage-retrieval.md) for the data schema and privacy considerations.

## Read an HTML story or a JATS article

Run either local example below using the same shell. Both documents are invented. The first example requires a list of sources, while the second reads the reference list from the XML.

    python3 -m noticetrace locate --queries examples/documents/input.csv --articles examples/documents/html --region story --include-text --out news
    python3 -m noticetrace locate --jats examples/documents/jats --include-text --out journal

Open **journal/locate.html**. Follow the citation to its paragraph and compare it with the title ranking. **journal/citations.csv** carries explicit cross-references into the desk workflow. A reduced replay keeps the rankings but omits the marked locations and the original paragraphs. See the [document requirements](docs/passage-retrieval.md#whole-documents).

## Choose a task

| Starting point | Commands | Guide |
| --- | --- | --- |
| Titles and possible passages in the same story | locate, desk | [Within-story retrieval](docs/passage-retrieval.md) |
| An article, passage and prior or revised value | form, inputs, trace, history | [Passage audit](docs/passage-workflow.md) |
| A directory of news HTML | intake, follow, desk, phrases | [News pages and exact wording](docs/passage-workflow.md#multiple-news-pages) |
| News stories already coded for research use | mentions, follow, desk | [Unlinked mentions and HTML comparisons](docs/coded-mentions.md) |
| A list of article DOIs or paper–notice pairs | follow, pairs, audit, evaluate, diff | [Fields and matching rules](docs/methods.md) |
| A correction and a possible retraction about the same paper | audit | [Read the evidence for an exact pair](docs/status.md) |
| A journal catalogue with weak index links | leads | [Title proposals and abstentions](docs/title-screen.md) |
| Conflicting article IDs or buttons | jats, pdf-links | [Publisher comparisons and preparation](docs/destinations.md) |
| A reproducibility check | validation scripts | [Evidence and limitations](docs/validation.md) |

## Reproduce the paper

For the table inputs and interactive views of Table 4 and Tables S18–S20, S22 and S23, run `python3 validation/reproduce_paper.py --out displays` from this folder. The command requires only Python. See [paper/README.md](paper/README.md) for optional figure and video generation. Open `displays/label_view.html` to compare notice types and `displays/editorial.html` to inspect six strategies on historical editorial prompts. The Chinese file is `displays/editorial_zh.html`. See [editorial records](docs/editorial-prompts.md) for the external study, CC BY-SA 4.0 adaptation and limits on interpretation. Open `displays/mentions/coverage.html` for a [400-story comparison](docs/coded-mentions.md) with the public coding by Fleerackers et al. Open `displays/excerpts.html` and `displays/sections.html` for the reference labels after ranking. Search F073 and G018 for first choices that differ from the reference. The full validation sequence follows.

No network is needed to run this block. Use a standard Python build with SQLite. Choose unused output names. The repository contains examples and tests. The installable wheel contains the software alone.

```sh
export PYTHONPATH="$PWD/src"
python3 -m unittest discover -s tests
python3 validation/pubmed_check.py
python3 validation/pubmed_check.py --snapshot examples/calendar2024.json --evidence validation/pubmed_calendar.json
for program in verify verify_v2 verify_v3 verify_v4 title_check closed_titles compare_citecheck extra_checks repeat_check portability pathways_check geometry_check line_check digest_check phrase_check visibility_check visual_check status_check
do
    python3 "validation/$program.py" || exit 1
done
python3 validation/sql_check.py --rows limits.csv
python3 validation/prompt_check.py
python3 validation/mentions_check.py
python3 validation/passage_check.py
python3 validation/section_check.py
python3 validation/value_check.py
python3 validation/replay.py --out out-paper
```

The replay writes 347 files. The checks use frozen records. Browser measurements, earlier human observations and local assessments are data inputs. Replaying the files cannot recover a publisher page that later changed. The [two visual follow-ups](docs/visual-check.md) include a check of the map legend against the deposited counts. See the [source and reuse notes](docs/data.md) before distributing data.

| Open under out-paper/ | What to check |
| --- | --- |
| starter/locate.html | Try a tie, a missing title and a search without common terms on constructed text |
| locate/locate.html | Rank the candidates for 467 story and DOI pairs without the original assignment key |
| sections/locate.html | Rank the masked digest sections against 639 source titles before inspecting link locations |
| primers/locate.html | Rank paragraphs for 406 references in 44 Primers using title terms, before looking at the XML citations |
| mentions/coverage.html | Select Candidate despite no link. Compare F058 and F073, then open their exact records in the worksheet |
| timeline/trace.html | Two uses, two notices and the archived copies in Fig. 2 |
| visibility_scores/comparison.html | One specified link per article among 3,177 published pairs |
| visibility/report.html | Select cross-index status, then search 42816239 in Notice ID only and compare the target IDs |
| status_extension/report.html | Inspect labels for a separate set of 595 supplied pairs |
| calendar_discovery/report.html | Search for withdrawal and examine the notice’s own status |
| challenge_xml/target_checks.html | D057 links two different research topics |
| repeated_xml/target_checks.html | M040 compares the embedded, linked and displayed identifiers |
| pdf_334_joined/link_map.html | R006 has a split DOI whose two actions point to the notice itself |
| digest_checked/desk.html | Search G036, where the two dates reverse the temporal order |
| phrases/phrases.html | G061 contains an earlier title inside its longer replacement |

## Run a single task offline

```sh
noticetrace desk examples/editorial/follow.json examples/editorial/items.csv --events examples/editorial/events.csv --out out-desk
noticetrace audit examples/calendar2024.json --out out-calendar
noticetrace audit examples/cohort/follow.json --out out-cohort
python3 validation/communication_cases.py selected.csv
noticetrace evaluate examples/communication/follow.json selected.csv --out out-comm
noticetrace audit examples/communication/pairs.json --out out-directions
noticetrace leads examples/titles/catalogue.csv --inspection examples/titles/inspection.csv --snapshot examples/titles/follow.json --out out-titles
noticetrace jats examples/publisher/selection_xml --out out-xml
noticetrace evaluate examples/publisher/follow.json examples/publisher/reference.csv --out out-check
noticetrace review examples/calendar2024.json examples/publisher_review.csv --out out-web
noticetrace reconcile examples/calendar2024.json validation/pubmed_calendar.json --out hints.csv
```

Open **out-desk/desk.html**. Search for D02. Compare the digest date, the republication date and the later notice. Save progress before closing. See [the editor guide](docs/editorial.md).

Open **out-comm/comparison.html** to check the 20 missed links among 28 publisher-sourced communication cases. Select Public Opinion Quarterly and search for nfz005 to inspect the seven pairs in one notice. The optional source_url, journal and case_id in a reference file are attached after discovery. Open **out-titles/leads.html** and search for T018 to see a case in which the notice title helped. The title check requires a journal catalogue. It writes tentative pairs separately, without altering the retrieval score. See [how to review leads](docs/title-screen.md) and the [optional comparison of two article versions](docs/editorial.md).

Open **out-paper/checklist/desk.html** for three publishing research prompts. T018 shows how an inspected title lead enters a worksheet as local evidence. T086 retains a separate index link, and T007 has no eligible candidate. Only reviewed, supported links for the requested items are exported. See [how to prepare a local handoff](docs/title-screen.md). For the additional post hoc check against all 50 PLOS notices, run python3 validation/closed_titles.py --details closed-check.csv.

See [the separate analysis of missed links](docs/abstentions.md). Open **out-paper/residual_scores/comparison.html** to inspect the ten links absent from both routes. The joint notice ending in hqaa006 names five items, including a corrigendum.

Open the calendar report.html locally, switch between English and Chinese, filter the Crossref direction counts or search for PMID 38504387. Expand the row to inspect all three article-side target DOIs. The report is self-contained. Clicking a source link opens a live record that can change over time. CSV is UTF-8 with a BOM. Open identifier columns as text. The JSON snapshot keeps the original arrays and paired field values.

The calendar example contains 855 notices, 846 pairs, 749 bidirectional Crossref matches and 97 pairs without a qualifying match on either side. Twelve notices have no target PMID, and three have two targets each. The May pilot is a subset. Try searching 39243452. The same notice identifies two different articles in MED and only one of them in Crossref. The 32 external DOI pairs are a separate frame with one overlapping pair. The publisher review is a deliberately selected subset and does not support population estimates. See [data provenance](docs/data.md) and [methods](docs/methods.md) before interpreting either.

## Collect new observations online

```sh
noticetrace calendar 2024 --start-day 6 --end-day 7 --cache cache-cal --out year.json
noticetrace follow examples/seeds.txt --cache cache-follow --out found.json
noticetrace audit found.json --out out-found
noticetrace collect 2024-05-06 2024-05-07 --cache cache-1 --out first.json
noticetrace audit first.json --out out-first
noticetrace pairs examples/external.csv --cache cache-2 --out list.json --label "Hepkema 2026, 10.5281/zenodo.21133475, CC BY 4.0, 32-pair subset"
noticetrace collect 2024-05-06 2024-05-07 --cache cache-3 --out second.json
noticetrace diff first.json second.json --out changes.json
```

The date window is inclusive and applies to the first publication date of the notice. The pair file must have headers `article_doi,notice_doi`. A raw inspection file with an assessment column is rejected. Other extra columns are ignored. Only use identifiers that may be submitted to the public APIs. The program contacts Europe PMC and Crossref in sequence. For large jobs start with a small interval and review the providers' service policies. A fresh observation requires a new cache. Reusing the cache resumes a job and preserves earlier timestamps. Live results can differ from the frozen examples. If a query fails, inspect the error and retry. A mismatched or failed Crossref response is retained as unavailable.

The calendar command collects days 6 and 7 of each month by default. Date and CSV inputs retain the earlier one-record retrieval mode. The calendar and follow commands use grouped Crossref retrieval (up to 36 identifiers at a time), with individual lookups for missing or ambiguous results. For details see [the calendar and web examples](docs/evaluation.md).

## Use an independently coded story sample

```sh
noticetrace mentions examples/mentions/coded.csv --snapshot examples/mentions/lookup.json --out out-mentions
```

The offline view preserves mentions without a link, stories without research, unsupported IDs and unobserved pages. Use `intake --hints` with local HTML to flag DOI-shaped paths for comparison against identifiers already supplied in the coding. See [the field guide and source credit](docs/coded-mentions.md).

## Run a new editorial check

```sh
noticetrace origins examples/editorial/items.csv --out papers.txt
noticetrace follow papers.txt --cache cache-editorial --out editorial.json
noticetrace desk editorial.json examples/editorial/items.csv --events examples/editorial/events.csv --out out-editorial
```

Only the middle step is online. The first step extracts unique article identifiers. The last accepts an optional local event table. The discoveries in the example were collected independently of those notes. Review privacy, identifiers and field definitions in [the worksheet guide](docs/editorial.md) before using unpublished material.

## Editorial workflow

To start from a story's sources, create a text file with one original article DOI per line. Run `noticetrace follow articles.txt --cache cache-new --out found.json`, then `noticetrace audit found.json --out out-found`. Read `seeds.csv` for every input including zero-candidate articles. Review `discovery.csv` for the source of each candidate. Read `other_updates.csv` for labels outside the selected types, including addenda or retractions when present, and malformed target records. A blank candidate list is inconclusive. Check the publication itself before deciding whether an editorial amendment is warranted.

To check a saved publisher page, run `noticetrace anchors saved.html --page-url https://example.org/article --target-doi 10.1234/correction --target-url https://example.org/notice --out links.json`. Replace the example URLs and DOI. This offline scan inspects literal HTML anchors, including relative links and DOI resolvers. It does not execute scripts, follow redirects or verify article identity. Confirm identity, location and context before assigning evidence codes. No HTML is redistributed.

To combine web observations with the pair table, follow the UTF-8 CSV schema of `examples/publisher_review.csv`. Translations in subject_zh, a_evidence_zh and n_evidence_zh are optional. See the [evidence definitions](docs/evaluation.md). Use one row per ordered pair. The command refuses duplicate, unmatched and ambiguous joins. Keep a separate file per observer and round.

## Outputs and reproducibility

- `review_flags.csv` locates competing labels on one link, cross-index status evidence for the same identifiers, updates to a notice and selected status signals about the paper. The table keeps one row per contributing field, including repeated evidence. Count distinct pairs with each flag. A pair can have several flags.
- `evaluate` produces `reference_results.csv`, `additional.csv`, `workload.csv`, `comparison.html` and `summary.json`. A query without a positive reference remains in the workload file. Unlisted links require separate inspection.
- `leads` writes title_review.csv, leads.html and summary.json, including explicit reasons for abstention. It supplies an empty inspection form and a deduplicated input list for follow. With --for-desk and --inspection it also exports supported local evidence for the selected articles.
- `jats` reads a flat directory of local XML files and writes a document-level log and the article–notice list. The example XML files are reduced projections.
- `desk` returns a bilingual HTML worksheet, queue.csv and summary.json. It can be run directly on an archived discovery snapshot.

- `pairs.csv` records the two identifiers for each endpoint, four checks, Crossref pair class, field values, provenance labels and response codes. Semicolon-separated display columns are for inspection. Parse JSON for lossless target arrays.
- `sensitivity.csv` retains one record per pair and starting side. Six rules distinguish type, order and target assumptions. Missing evaluations have blank indicators. Open “Compare matching rules” in the HTML for a summary. The “Differs from default” filter isolates disagreements by rule and starting side. Choices with no disagreements are omitted. Counts in the table refer to the full input. In the calendar example select Article · First entry to see the 21 pairs that a first-entry restriction would lose.
- `excluded.csv` lists MED notices without a numeric MED target PMID. In imported-pair mode, missing MED identifiers stay in the pair table.
- `summary.json` contains sample sizes, counts, query or attribution, and retrieval time. `report.html` displays the same checks.
- `diff` reports field-level changes between paired rows, including changes in frame membership. Compare exclusion files separately. A change in observed metadata cannot date the underlying editorial action.
- `validation/verify.py` reconstructs the typed DOI edge sets and three matching rules using the archived data. `validation/pubmed_check.py` checks the pilot MED projection against a separately parsed PubMed XML projection. `validation/review_sheet.py` creates an empty publisher-page review form.

## Scope and credit

MIT proposed for the code and original documentation, subject to contributor approval before public release. [LICENSE.txt](LICENSE.txt) and [Licence.txt](Licence.txt) are identical. The two spellings follow the journal guide and its Word template. The data have separate sources and terms. Projected DOI pairs and repeat counts from [Ursić et al.](https://osf.io/mw3uh/) are distributed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). PubMed records courtesy of the U.S. National Library of Medicine, via Europe PMC and NCBI. No endorsement implied. See [NCBI disclaimer and copyright](https://www.ncbi.nlm.nih.gov/home/about/policies/). Metadata also come from [Crossref](https://www.crossref.org/documentation/retrieve-metadata/). The 3,177-row visibility projection, the 32-pair subset and the first 32 article identifiers in seeds.txt are adapted from [W. Hepkema (2026)](https://doi.org/10.5281/zenodo.21133475), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The identifier columns were normalized and reordered. The full projection preserves the original publisher observation, correction year and update type. Only the pilot was subsampled.

There is no language model in the audit or matching logic. Human review and release decisions are pending.
