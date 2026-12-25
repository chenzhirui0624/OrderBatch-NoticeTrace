# Checking a source in an existing story

Each row represents a specific use of one source. A story referring to two papers needs two identifiers for its two uses. Two passages relying on the same paper can be assessed separately. NoticeTrace does not extract claims from prose. The user supplies short locators and, optionally, a note on what a publisher reports having changed.

## Inputs

Use UTF-8 CSV with one header row. [items.csv](../examples/editorial/items.csv) shows the seven available fields. Required values are item_id, locator and article_doi. Optional fields are outlet, published (YYYY-MM-DD), item_url and locator_zh. Give each row a unique item_id. Use a public URL or leave it empty. Editors can substitute internal labels for unpublished text.

The optional [events.csv](../examples/editorial/events.csv) requires article_doi and notice_doi. One ordered pair per row. Combine notes for a pair before import. Optional fields are notice_date, source_url, event_date, change_note and change_note_zh. Dates are complete calendar days. The output from the jats command can supply the pair and notice_date fields. Use the relevant subset for these items and verify publisher identity before adding narrative notes. A local pair on its own is marked separately. Local evidence never changes the index retrieval scores.

The [article key file](../examples/editorial/origins.txt) contains two article identifiers. The [retrieval projection](../examples/editorial/follow.json) was collected using only these inputs. Opening the worksheet, editing notes and exporting data run locally. Following any link contacts an external website. During live collection Europe PMC and Crossref receive DOI or PMID requests. Query logs expose the selected papers. Do not submit confidential identifiers. The HTML file, CSV and saved JSON contain local work and are not encrypted.

## Three documented uses

D01 appeared in [Library Journal infoDOCKET on 7 May 2025](https://www.infodocket.com/2025/05/07/journal-article-the-role-of-science-in-the-climate-change-discussions-on-reddit/). D02 appeared in the [Muser Press climate digest on 9 May 2025](https://www.muser.press/2025/05/09/climate-science-digest-may-9-2025/). Both refer to [Cornale and colleagues](https://doi.org/10.1371/journal.pclm.0000541). The [publisher notice](https://journals.plos.org/climate/article?id=10.1371/journal.pclm.0000657) reports a republication on 28 May and appeared on 10 June. The interval from publication of a public item to the notice is 34 days for D01 and 32 for D02. The corresponding intervals to republication are 21 and 19 days. The digest discusses a proportion of links. The notice concerns the placement of external links in the paper. A reviewer can compare the two versions linked by the publisher before making any judgement.

D03 is an [eLife release distributed by EurekAlert! on 19 April 2022](https://www.eurekalert.org/news-releases/950088). The [notice of 20 August 2025](https://doi.org/10.7554/eLife.108912) for [the original paper](https://doi.org/10.7554/eLife.75345) concerns images. Trace any passage of interest to the relevant figures before deciding on an editorial response. The article-change day was not supplied independently. The corresponding field is empty.

These cases were chosen for illustration within the publisher sample. They comprise a research listing, a digest and an institutional release. They cannot measure journalistic response. Notes and locators are original AI-assisted descriptions. The supplied decisions are blank.

## Interpreting results

- Read the article date, the locally supplied date of change, the publisher notice date and the first-publication date from MED separately. The displayed interval is the notice day minus the public item day. A negative interval means the item was published later. A disagreement between the two notice dates suppresses the interval. The interval cannot establish when an editor knew of the update.
- Every supplied source must have been queried. A queried paper without any candidate still has a row. Incomplete MED lookup or unresolved targets should prompt a search of the publisher's records. Review flags refer to update metadata and never direct an editorial decision.
- Choose an assessment, record the reason and **save progress** to a local JSON file. Restore it in an unchanged copy of the same worksheet. The check uses a digest of the queue and row identifiers to reject a different batch. It is an accidental-mismatch check. There is no authenticated signing or access control.
- **Export all decisions** includes hidden and filtered rows, pending items and notes. Fields starting with common spreadsheet formula prefixes are escaped. Use the JSON version to preserve original note text. Join exported decisions to queue.csv by item_id, article_doi and notice_doi, including the empty notice DOI for an unmatched item. Avoid sharing any private material.
- To follow a source again, collect with a new cache. Compare index snapshots with diff. Each new worksheet starts with pending assessments to avoid silently carrying a decision across a changed batch.

## Checking a number across two PDF versions

The Muser Press item reports the share of links to scientific sources in posts and comments. The publisher offers [S1, original](https://doi.org/10.1371/journal.pclm.0000657.s001) and [S2, corrected](https://doi.org/10.1371/journal.pclm.0000657.s002) in its [notice](https://journals.plos.org/climate/article?id=10.1371/journal.pclm.0000657). An additional analysis read the abstract on page 1 of each PDF with pypdf 6.21.4. It split the extraction at the headings Abstract and Introduction and collapsed whitespace to single spaces. The two strings of 1,501 characters were identical, including 4.0% for posts and 6.5% for comments. This verifies those reported percentages against the two abstracts. It cannot establish equivalence of the whole documents or the accuracy of the underlying estimates. The two files have 17 and 16 pages.

See [recorded measurements](../validation/versions.json). To repeat this separate, optional case check, save the two PDFs locally as S1.pdf and S2.pdf. Use Python 3.12 with pypdf 6.21.4 in a separate environment. The ordinary software and offline test suite do not require PDF parsing. The worksheet cannot infer a passage's relevance or read the PDFs on its own.

    python3 validation/version_check.py S1.pdf S2.pdf

The comparison checks publisher files and extraction version as well as the recorded values. Files from a later date may differ. No study PDF or third-party abstract is distributed.
