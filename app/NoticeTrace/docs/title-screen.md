# Reviewing titles separately from index relations

A correction can be indexed under a distinctive title even when its record provides no structured link. [Uppala and colleagues](https://arxiv.org/abs/2210.09553) previously studied title detection of publication notices. The leads command uses a conservative exact rule for local review. It does not implement their full method. A proposal has no effect on follow, audit or evaluate.

## Using the example

    noticetrace leads examples/titles/catalogue.csv --out out-leads
    noticetrace leads examples/titles/catalogue.csv --inspection examples/titles/inspection.csv --snapshot examples/titles/follow.json --out out-annotated

The first command needs only the catalogue. The second attaches separate observations and conventional discovery results **after** proposing pairs. Open leads.html and inspect T018. Its notice describes word changes in a paper on British publishing. The linked document supplies the article DOI. Compare T086, where a structured link could be recovered even though the publisher text could not be checked, and T007, where only an indirect association was seen.

Read the title_review.csv table as text. The proposed DOI column is called possible_article_doi to prevent accidental import as confirmed evidence. In a new review, check the notice and the article, author names, bibliographic coordinates, the exact DOI and any later updates. If the evidence is adequate, record the confirmed pair and source in a separate local event table for desk. Keep the original title list and decision log.

## Input and rule

Use UTF-8 CSV. The required columns are journal, doi, year and title. Subtitle is optional, with the lowercase header subtitle. Use one DOI per row and one consistent journal label per title. The publication year is four digits. Other columns have no role. The catalogue can include research papers, book reviews, corrections and other material. Empty titles are counted. Duplicate DOIs stop the command.

The rule removes simple markup, decodes HTML entities, applies Unicode NFKC and case folding and treats non-alphanumeric characters as separators. It joins title and subtitle in that order. It considers an initial correction, corrigendum or erratum token and drops an optional following to, for or of. Another label-prefixed record cannot serve as the original. A proposal requires at least five residual tokens, a unique exact title match within the journal and an original year no later than the notice year. The five-token cutoff is a design choice. It was not tuned on the extension data. Within-year ordering is unknown.

A generic label, a short title, no match, only later matches or multiple eligible matches produces a separate reason for abstaining. The match_count column counts title-equal eligible records before the length check. A title beginning with Correction may refer to a different subject. For example, one of the unpaired records concerns correcting misinformation. A prefix does not establish a notice type. Alternate spellings, language, unrelated translations, joint notices and incomplete catalogues all pose problems. The English labels and token threshold are unsuitable for many languages. The display language has no effect on matching.

The optional inspection CSV requires case_id, article_doi, notice_doi, assessment, source_url, checked_utc and method. Use a unique case_id for each examined pair, an HTTP(S) source and one of supported, uncertain, unavailable and contradicted. The program rejects mismatched or duplicate pairs. Checked dates and method labels are observer-supplied. A follow snapshot, when included, must cover each proposed original. A returned route only refers to a match of that exact pair. Inspect source availability and the saved requests before interpreting a non-return.

## Frozen exercise

Read the [local plan](titles-protocol.md) and [change to the ISSN query](titles-amendment.md). This is an additional exploratory check. The 28 publisher pairs had already been inspected when the rule was chosen. The five extension titles were selected and recorded before the catalogue comparison. Neither the plan nor its amendment was publicly registered. The records are limited to the Crossref journal-article filter and publication dates from 1 January 2010 through 21 December 2026. Use of print or electronic ISSN within a query reduces omissions. The result is a catalogue returned by the service. Publication completeness is unknown.

The [journal list](../examples/titles/journals.csv) specifies the groups. The records.json projection preserves titles, dates, identifiers and update fields and the request ledger. The matcher receives only the five columns in catalogue.csv. Two titles starting with @ have a leading apostrophe in the CSV for spreadsheet import. The original values are in JSON and normalization ignores that punctuation. The validation program rebuilds title tokens separately, checks the entire proposal set and both directions of Crossref relations, and compares them with the results from submitting only the 71 unique proposed article DOIs to follow. All were assessed by Crossref and none had MED records.

| Journal group | Records | Titles with prefix | Proposed | Structured links in catalogue | In both | Publisher support for a proposal without an index match |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Six exploration journals | 6,256 | 89 | 46 | 19 | 0 | 44 |
| Five extension journals | 5,665 | 42 | 26 | 11 | 3 | 23 |
| All eleven | 11,921 | 131 | 72 | 30 | 3 | 67 |

All 28 original discipline-specific pairs have both identifiers in the catalogues. Seven of the twenty pairs missed by structured retrieval were proposed by title. None of the eight pairs retrieved by structured links had informative notice titles. Thirteen remained absent from both outputs. Do not pool the 28 with the catalogue observations.

For all 72 proposals, an AI-assisted inspection sought an explicit counterpart DOI in indexed publisher material, searching by notice DOI and checking the relation context. An issue list alone did not qualify. In [inspection.csv](../examples/titles/inspection.csv), 69 have support, including one from an original article's correction link (T002) and one from an indexed notice PDF (T047). Two could not be inspected adequately (T011 and T086). One lacked a sufficiently explicit identifier (T007). No contradiction was found among the inspected cases. Three of the 72 pairs appeared in structured discovery, two of which had publisher support. This leaves 67 supported leads without a retrieved typed link. The five further journals account for 23 of these. Conversely eight catalogue links from Journalism Practice had only a generic label. The two routes are complementary in this exercise. The publication pages and the index may reflect common upstream records.

These observations are limited to the inspected indexed text, which may be stale. The support labels are unblinded and lack independent human replication. A [separate search of eight residual records in the five extension journals](abstentions.md) found ten further links outside both routes. The unpaired records in the original six journals were not systematically reviewed in this exercise. These counts cannot establish the precision or sensitivity of the rule across journals, and titles under other prefixes were not sampled. No automatic judgement about a news passage is made.

## Repeating the analysis

    python3 validation/title_check.py
    python3 validation/title_catalogue.py --cache title-cache --out new-catalogue
    noticetrace leads new-catalogue/catalogue.csv --out fresh-leads

The first command is offline and compares the recorded results with validation/titles.json. The second queries Crossref for the listed titles and time window. The third works offline. A fresh catalogue can change, requiring new inspection and new identifiers for follow. Avoid carrying over judgements silently. The optional comparison uses the local observations and has no access to the underlying pages.

## From a catalogue to an editorial worksheet

Every run also writes proposed_origins.txt for a separate follow query and inspection_blank.csv for independent review. The latter has no assessments. Identifiers such as T018 are positions in that particular list, so match observations by both DOIs and retain the catalogue. In your own copy supply a stable case identifier, the ordered pair, a source link, the observation day in YYYY-MM-DD form, the method or observer, and an assessment. Use a distinct copy per observer. Leave out rows that have not been examined. Record lack of access as unavailable and insufficient evidence as uncertain. Avoid converting subject similarity into a positive judgement.

    noticetrace leads examples/titles/catalogue.csv --inspection examples/titles/inspection.csv --snapshot examples/titles/follow.json --for-desk examples/titles/checklist.csv --out checked
    noticetrace desk examples/titles/follow.json examples/titles/checklist.csv --events checked/events.csv --out evidence

Only assessments explicitly marked supported for source DOIs in the specified item list pass into events.csv. This is an export of the observer's assessment. The software cannot validate the publisher text. The inspection day accompanies the link in the note and is never used as the correction day. No approval of a passage is inferred. A raw inspection file cannot be used directly for desk events or as a reference list. For publisher-pair evaluation use a separately prepared reference list with explicit inclusion criteria.

The three [example review prompts](../examples/titles/checklist.csv) illustrate work on publications, without identifying a news story or an actual response. Open evidence/desk.html. T018 has a publisher reference without a retrieved index link. T086 retains its index link without a local judgement supporting the proposed pair. T007 has no eligible evidence from either route. That status only describes the two inputs. The full list of leads and reasons for abstention remains in checked/leads.html.

## A complete check within two PLOS lists

See the [post hoc diagnostic plan](closed-check.md). This reuses the same cohort as Table 2 and adds the titles from four PLOS queries. These records contain 975 distinctive research titles and 50 prefixed notices with no missing titles. For 25 notices, the XML counterpart was in the catalogue. The rule proposed that target in all 25 cases. The other 25 had an XML counterpart outside the catalogue, and received no proposal. No research article generated a notice proposal. The consistent PLOS title format and the absence of duplicate research titles limit transfer to other publishers. These observations are not an independent test of newsroom use.

    python3 validation/closed_titles.py --details check.csv
    noticetrace leads examples/cohort/screen/catalogue.csv --out plos-titles

The first command tests all publisher targets and writes one row per notice, plus any non-notice proposals. The second uses only the four fields journal, DOI, year and title. To retrieve a new set of titles with the original queries, pass --collect fresh --cache title-cache-new to the first command with a different output name. It stops on changes to membership. The command checks the archived XML references even when refreshing the titles.
