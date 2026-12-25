# Checking a correction label against a status label

An article may have two different notices, such as a correction of an attribution and a later retraction. Sometimes a single notice DOI carries several labels. The distinction changes which record an editor has to open.

## Inspect one pair

From the project root, choose an empty output location and run

    export PYTHONPATH="$PWD/src"
    python3 -m noticetrace audit examples/visibility/follow.json --out audit-visibility
    python3 -m noticetrace audit examples/status_frame/known.json --out audit-later

1. Open `audit-visibility/report.html`, choose the cross-index warning in **Status review** and search for 42816239. All evidence returns two rows. One article has an earlier notice whose evidence mentions the later notice. Choose **Notice ID only** to isolate the record with PMID 42816239. The two services point to the same target with different labels. Expand the row. Compare the raw DOI and PMID targets. The field numbers are one-based within the recorded object.
2. In `audit-later/report.html` search for 42527179. Check both Crossref labels, including their recorded sources. The same target counts once. Next search 42439586. A general article warning does not by itself tell you that this erratum is a retraction.
3. For a local citation, append `#pair-N` to report.html using the one-based row number from this particular report, for example `#pair-215` in the supplied later result. Keep the DOI pair for comparisons across runs. Numbers can change with new data.
4. Follow an external link only when needed. It opens a live service. The raw evidence in `review_flags.csv` describes the earlier observation. A later publication notice or editorial decision can change its meaning.

## What triggers the warning?

The two comparison roles are strictly directed from the paper to the notice and from the notice to the paper. For a given pair the check accepts evidence from either direction in each service. Crossref needs usable responses with exact source and destination DOIs. MED needs the associated PMIDs and an edge to the specified counterpart with source MED.

| Family | Crossref type | MED paper to notice | MED notice to paper |
| --- | --- | --- | --- |
| Correction | correction, erratum, corrigendum | Erratum in | Erratum for |
| Status | retraction, partial_retraction, withdrawal, expression_of_concern | Retraction in, Partial retraction in, Expression of concern in | Retraction of, Partial retraction of, Expression of concern for |

A `cross_index_status` flag requires one family in one service and the other family in the second. Both can occur in one service. The row keeps the relevant type, raw identifier, array position and source even if another field supports the same relationship. Duplicate entries stay in the evidence log. A separate `mixed_labels` flag uses Crossref alone, `article_status` can refer to another notice, and `notice_update` describes a change to a notice itself. No flag modifies retrieval or removes a row.

The four standard match columns count only correction links. A status link can therefore correctly appear as **Other type**. A blank flag cannot establish that a paper is current. Missing or ambiguous identifiers can prevent comparison. The default article lookup does not search a full retraction registry.

## Reproduce the observations

    python3 validation/status_frame.py
    python3 validation/status_check.py --out inspected-labels

The second command checks the [sampling plan](status-extension.md) and recorded digests, regenerates the selected pairs, reads relation arrays separately and compares them with the public code. It exports two CSVs aligned to the English or Chinese HTML reports via `report_row`. All commands above are offline. The original search dates were 22 December 2026 UTC.

- `status_visibility.csv` covers 3,407 distinct pairs returned on 3,177 earlier study articles. The [original visibility data](https://doi.org/10.5281/zenodo.21133475) and adaptation are credited in [data.md](data.md). The [exploratory comparison](status-plan.md) tested explicit leading title words for all 3,397 Crossref candidates. Of these, 3,391 had a single usable title, three none, one several and two returned a different DOI. No new title is imputed for an unmatched request. Fresh PubMed XML covered 44 PMIDs in the 25 flagged pairs. A blank PubMed check for the rest means untested.
- `status_extension.csv` covers 595 known pairs from 594 papers. The search separately selected 197 retraction notices, 199 expressions of concern and 199 published errata by MED type, after the exclusions in the plan. It used supplied PMIDs and DOI pairs, retaining one missing Crossref record. Each row states its notice prefix, journal, repeat count for the paper, source labels, matching entries, PubMed checks and later title measurement. Checks for record identity use the MED records supplied for that group. They do not establish uniqueness across the entire index.
- The [follow-up](status-followup.md) examines concentration after seeing the flags. All 70 flagged retractions used the same notice prefix. The two flagged expressions of concern shared a second prefix. Prefixes, labels and the number of targets can cluster by source. Selection by MED category changes the denominator. Interpreting the fraction of all 595 as a population estimate would be misleading.
- The two MED samples and PubMed have related provenance. A comparison with the NCBI XML is a second retrieval and parsing check. Neither the comparison nor the second implementation supplies an independent human judgement. Label disagreement alone cannot determine responsibility, publication status or an editorial action.

## Recollecting public metadata

Use the distributed files for an exact replay. Live runs require network access and may differ. Read the service usage conditions. Use fresh directories, keep caches outside the distribution, run one collection at a time and limit repeated queries. The validation commands use [Europe PMC MED](https://europepmc.org/RestfulWebService), [Crossref REST](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) and [NCBI E-utilities](https://www.ncbi.nlm.nih.gov/books/NBK25501/). Crossref fields can include data from Retraction Watch. See [Crossref’s description of that dataset](https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/).

    python3 validation/status_frame.py --online --cache local/med --out local/selection
    python3 validation/status_queries.py --online pubmed --folder local/selection --cache local/ncbi
    python3 validation/status_queries.py --online crossref --folder local/selection --cache local/cr
    python3 -m noticetrace audit local/selection/known.json --out local/new-report

The optional commands below remeasure the original frozen candidate lists, independently of any new selection.

    python3 validation/status_input.py --online --out local/linked
    python3 validation/status_titles.py --online --cache local/first-titles --out local/original.json
    python3 validation/status_titles.py --online --extension --cache local/later-titles --out local/later.json

`status_input.py --med-cache` is for the original collector with its original Europe PMC response cache. That cache is omitted. The shared projection ties each type list to original request indices. Status and title checks ship just the required bibliographic fields, request information and checksums where available. A checksum cannot recover a response.
