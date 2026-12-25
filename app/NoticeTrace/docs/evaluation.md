# Evaluating NoticeTrace 0.2

All example observations were made on 22 December 2026 UTC. Publication-date windows refer to 2024. The four principal examples answer different questions. Do not add their denominators.

## Calendar frame

Europe PMC MED records marked Published Erratum were selected on the sixth and seventh of each month in 2024, extending the dates of the initial May pilot. The dates include weekends and vary considerably in volume. They are a convenience sample. For each of 12 queries the count was checked against all returned PMIDs. The 855 notices comprise 840 with one linked article, three with two and 12 with no structured target PMID. All 846 distinct targets were retrieved. The 110 pilot pairs are included once. See the exact searches, successful response hashes, timestamps and URLs in examples/calendar2024.json.

Grouped Crossref queries select DOI, updated-by and update-to. The 1,701 queried works came from 48 distinct successful batch URLs. The request hash belongs to the whole response and is shared by rows from that batch. This counts distinct successful URLs, not transport retries or elapsed time. The same projected arrays were observed in 221 older singleton lookups from the nested pilot. validation/verify_v2.py compares arrays, reconstructs typed edge sets and checks every pair. It also checks the separate PubMed XML projection. These comparisons validate transformations, not the publisher's intent.

The six columns of sensitivity.csv are literal (correction only), first (the three labels at array position one only), standard (all three labels anywhere), with_addendum (standard plus addendum), any_type (exact DOI anywhere regardless of label) and any_target (any valid DOI with a standard type, ignoring identity). All rules except any_target require the specified target. The first_doi and first_type columns record the original first entry. The pair table and HTML retain provider array order. Only diff normalizes order to avoid flagging a rearrangement as a change to the links. Compare rows of the same side on the same assessable frame. A wrong-target link cannot confirm the requested pair.

## Missing identifiers

Run validation/pubmed_check.py with the options below to verify the frozen PubMed projection. To recollect it add --fetch and choose a new evidence path. The XML script requests at most 75 PMIDs per call. Run reconcile to keep the generated candidate hints separate. The optional final command checks an imported list of the 11 nonblank hints online.

```sh
python3 validation/pubmed_check.py --snapshot examples/calendar2024.json --evidence validation/pubmed_calendar.json
noticetrace reconcile examples/calendar2024.json validation/pubmed_calendar.json --out hints.csv
noticetrace pairs examples/candidates.csv --out checked-hints.json --cache cache-hints
```

The XML view extracts DOI strings only from RefSource in ErratumFor elements without a PMID. Its simple pattern can retain trailing punctuation. Crossref targets come from the notice's update-to field. Six notices have concordant cues, four XML-only, one Crossref-only and one none. All are excluded from the primary frame. Candidate rechecking is exploratory and partly circular wherever Crossref supplied the lead. No candidate is promoted. The hint file is not a gold standard.

## Discovery from original article DOIs

The first 32 identifiers in seeds.txt come from the attributed external sample in docs/data.md. They were queried without supplying any notice identifiers. MED paths follow a unique matching article DOI to Erratum in PMIDs, then resolve notice DOIs. Crossref paths follow one of the three update types on the original DOI. Duplicate pairs are joined with both sources retained. The recheck examines both endpoints. Three pilot examples illustrate multiple notices and the contribution of MED. Two SoftwareX DOIs had no MED record and no qualifying Crossref update at capture time. None is an independently validated negative control. The 32-pair list was selected upstream using Crossref and one pair overlaps the calendar frame. Four of the 41 discovered pairs are in the calendar sample, including three from the pilot seeds. The recovery calculation tests the workflow, not population sensitivity. Additional candidates are not automatically errors.

## Publisher evidence

The original 26-pair pilot worksheet selected all 13 May pairs in the neither class and 13 of the 97 in both. The latter were selected by ascending SHA-256 of the string reference followed by the normalized article DOI, one tab, and notice DOI. Presentation order used the same computation with review as prefix. See validation/review_sheet.py. Group labels were absent on that form. The project was AI-assisted and unblinded at the workflow level. There was no independent human coding or inter-rater reliability estimate.

The 52 directions were examined separately using publisher landing pages, public full HTML, indexed renderings, article listings, search excerpts and publisher PDFs. The access date is the observation date. The date on which a search service indexed a page can be earlier. The CSV time identifies the initial coding pass. Some items were further checked on the same date. An update subject is a brief reading aid, not a rating of severity. P04 relies on the parallel German edition and the shared CCDC identifier, P12 on an archived publisher PDF and P22 on comparison of two archived article versions. The full P22 notice was unavailable. These auxiliary observations do not upgrade a link judgement.

| Code | Evidence |
| --- | --- |
| direct | Exact DOI resolver or verified counterpart URL in retrieved publisher HTML, with supporting href and response hash. |
| indexed | An exact anchor destination in a complete indexed rendering of a publisher page. Kept separate from direct retrieval. |
| mention | The inspected HTML explicitly names the other item but a target link was not verified. |
| indirect | Search excerpt, issue entry, preview or PDF supporting an association without verified HTML target. |
| not_seen | The inspected page material showed no exact counterpart link. Dynamic or inaccessible portions remain unobserved. |
| unknown | Evidence insufficient to assess the direction. |

The supplemental publisher_anchors.json logs a first attempt for every direction and a selection of alternative publisher routes. It records initial requests and available hashes, not the entire history of web searches. The direct positives can be checked against the stored anchor projections. Missing hits do not mean the publisher lacks a link. A reader can independently revisit URLs in publisher_review.csv. A new observation may disagree because a site, version, index, session or access route changed. Only public web citations and metadata are distributed. When citing results keep direct and indexed positives separate. Do not infer publication quality or user exposure from these selected cases.

## Offline checks

Run the README tests and validation scripts. The v2 verifier compares archived inputs with stored SHA-256 values, checks that the review rows match unique pairs and direct href evidence, reproduces article-path discovery, reconciles excluded notices and regenerates count tables. Hash checks establish consistency with the distributed files. They cannot authenticate a prior remote page without the original response.
