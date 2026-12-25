# Coded mentions and link coverage

A story may describe a paper without linking to it. A link to a publisher or a press release may also lack a DOI. Provide a coded source list to keep those uses in a study. The `mentions` command performs no live lookup. It reports missing data and preserves all input rows.

## Try the example

Run from the repository root in a POSIX shell. Choose fresh output directories.

    export PYTHONPATH="$PWD/src"
    m=examples/mentions
    python3 -m noticetrace mentions "$m/coded.csv" --out before
    python3 -m noticetrace mentions "$m/coded.csv" --snapshot "$m/lookup.json" --out checked
    python3 validation/mentions_check.py --out tables

Open `checked/coverage.html`. Select an outlet, then a group, then a row. `?lang=zh&view=hidden` opens the four unlinked candidate rows in Chinese. The worksheet opens on the exact ID. Save your decisions before following another link. External links leave the offline report only when clicked.

The first command creates a review of coverage and an `origins.txt` list. For a new sample, only the article identifiers need to leave your computer. To query current records, run `python3 -m noticetrace follow before/origins.txt --cache new-cache --out later.json`, then use `--snapshot later.json`. A later response may differ. If no identifiers qualify, there is no query to make. We advise checking all normalized IDs first.

## Input and output

Use UTF-8 CSV. A row describes a single source use. Include the following fields.

| Field | Contents |
| --- | --- |
| item_id | Unique ASCII label, starting with a letter or number. A period, underscore and hyphen are allowed after that. Up to 96 characters. |
| item_url | Public HTTP or HTTPS URL. Story identity is exact after removal of surrounding whitespace. |
| identifier | Original research identifier. A blank or unsupported one remains in the denominator. |
| mentioned | 1 for a source use. Use a single 0 row for a story without a source mention, leaving the identifier and linked fields blank. |
| linked | 1 if the codebook records a research link, 0 for absence, blank for unknown. |
| outlet, published, locator, locator_zh | Optional. Use YYYY-MM-DD for published. Do not mix publication dates, mention status or outlet labels within a URL. Provide a brief locator for the worksheet. |

The program exports `mentions.csv` with row-level eligibility, the HTML observation, the number of candidates and index warnings. A blank candidate count means unavailable or unqueried. Zero means no candidate retrieved for that particular input. It also exports `summary.json`, `items.csv` (DOI rows only), `origins.txt` (distinct DOI forms), `other_links.csv` (resolver pairs outside the coding), `coverage.html` and, with a query and eligible rows, `desk.html`. Multiple rows with the same paper stay separate. Unsupported identifiers, including spelling errors, require human review. A syntactically accepted DOI can still be unresolved.

For local HTML files see `python3 -m noticetrace intake --help`. Supply `--hints` with `--html` for optional host and DOI-shaped path observations. Pass the resulting `observations.json` with `--pages`. The file need cover only part of the sample. Missing or ambiguous HTML never counts as evidence of an absent anchor. A user needing a closer identity check can supply `--identity` to `intake` and restrict a page to one named region.

An exact resolver anchor is an HTTP(S) DOI resolver destination in scope with the supplied identifier after normalizing case and decoding the URL path once. A path on a different host can suggest a comparison only against a DOI already supplied for that same story. An extra final slash warrants review because a slash can belong to a DOI. Neither a suffix that looks like a version nor a trailing slash is stripped to create a match. If both spellings were supplied, the shorter is marked ambiguous. Path clues never add new targets to the lookup. Bare text, relative paths, scripts and links without a DOI path can escape observation.

## Published manual coding and our new comparison

Read the [study](https://doi.org/10.1007/s11192-022-04510-7), [Harvard Dataverse V2.1](https://doi.org/10.7910/DVN/WNDOFL), [codebook](https://dataverse.harvard.edu/api/access/datafile/6050038) and [credit](../examples/mentions/NOTICE.txt). The original two coders independently assessed 400 news stories from eight outlets in March and April 2021. They resolved discrepancies. We reuse their published records. They made no judgements of NoticeTrace outputs. Their positive link code includes a press release about the study. A different news story alone does not qualify.

To check the seven retained fields, download the [original CSV](https://dataverse.harvard.edu/api/access/datafile/6050037?format=original) and optionally the [TAB export](https://dataverse.harvard.edu/api/access/datafile/6050037). Use the original filenames or adjust the arguments below. The script verifies both digests before comparing the fields. No network access is required afterwards.

    python3 validation/mentions_input.py content_analysis_dataset.csv --tab content_analysis_dataset.tab
    python3 validation/mentions_check.py --source content_analysis_dataset.csv --tab content_analysis_dataset.tab

Of 400 stories, 172 had no recorded mention. The other 228 yielded 502 mentions, including 385 with a link and 117 without one. We retained 35 non-DOI inputs but made no DOI query for them. The other 467 rows represent 216 stories and 451 distinct DOI forms. Of these rows, 361 linked uses cover 352 distinct identifiers and 106 unlinked uses cover 105. The sets share six identifiers. A study restricted to positive link codes thus loses 99 distinct identifiers here. The design asks about selection given the published codes. It cannot measure parser recall in 2021.

Before examining lookup results we set the inclusion and overlap rules locally. The unchanged article-only lookup obtained one MED match on 327 papers. A further 118 had a Crossref record alone. Six had no such MED record and a Crossref 404. All 451 remain in the study. On 22 December 2026 UTC the lookup yielded 23 different paper–notice pairs across 20 stories. Twelve were in both indexes and 11 in MED alone. Removing three input DOIs also present in 17 earlier searches leaves 20 pairs on 448 inputs. All four unlinked cases remain. None of those four DOIs had a linked mention elsewhere in the sample.

`mentions_alerts.csv` lists the 23 rows with identifiers, routes and date fields. MED dates may reflect a publication month or issue. Their sequence relative to a story date does not establish when a reader first saw a notice. The attached links allow a closer check.

| Row | Story date | Source evidence and review question |
| --- | --- | --- |
| F044 | 26 Mar 2021 | The [2 April CDC notice](https://www.cdc.gov/mmwr/volumes/70/wr/mm7013a6.htm) concerns the alignment of a table. Was that part of the table used in the story? |
| F058 | 12 Mar 2021 | The [16 March publisher correction](https://doi.org/10.1038/s41467-021-22067-6) concerns a reporting file and data availability. Check whether either item was discussed in the roundup. |
| F073 | 16 Mar 2021 | The [indexed notice](https://pubmed.ncbi.nlm.nih.gov/29315744/) is from March 2018. The paper had an earlier correction when the story appeared. |
| F203 | 26 Mar 2021 | The [indexed notice](https://pubmed.ncbi.nlm.nih.gov/31461635/) is from September 2019. A story could already be drawing on a revised version. |

The latter two are candidates for checking the version used. No story is classified as wrong or in need of a correction. We verified numeric PubMed links using a separate XML parse for all 350 MED records in this search, and 348 in the editorial comparison. DOIs and both directions of the 23 and 161 numeric pairs agreed. Both paths reuse PubMed. Two and 27 XML entries, respectively, lacked the numeric target needed for an additional edge. SQL reconstructed the article-only routes separately. See [editorial records](editorial-prompts.md).

## Current HTML is a different observation

This replication uses only the previously published source codes, bibliographic records and lookup results. No later observations of those news pages are supplied. In the worksheet all 467 DOI rows therefore have unknown HTML evidence. A user with a separate, authorized archive can pass a local page observation file through the optional flag described above. Do not classify an unavailable page as a missing hyperlink or infer an earlier edition from a later one.

The optional [browser checks](validation.md#repeating-a-browser-check) also cover the linked HTML reports for Tables S19 and S20. To refresh the XML representation separately, the `fetch` function in `validation/pubmed_check.py` accepts the PMID keys of the `med` dictionary in either lookup. Any such live retrieval represents a new observation. Keep it outside the frozen data.

## Additional use of the source excerpts

The seven retained fields above support the DOI and link analysis. For [within-story retrieval](passage-retrieval.md), a separate step reads MentionExcerpt in the original CSV and tabular export locally. The new outputs retain title-specific counts and assignment identifiers only. A candidate excerpt may refer to several studies. A missing assignment does not exclude use of a source in another passage.
