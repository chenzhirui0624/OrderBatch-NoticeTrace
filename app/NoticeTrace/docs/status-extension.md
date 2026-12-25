# A separate test of article–notice status labels

Recorded locally on 22 December 2026 UTC, after implementing the cross-index status flag and examining the visibility dataset. The new sample has not been requested at the time of the plan. This is a development holdout with explicit exclusions and common providers. No public preregistration.

## Rationale

A pair with a correction label in one index may carry a retraction or an expression of concern in the other. Agreement on the target and agreement on the relation are different questions. Distinct records also link a paper to separate corrective and status notices. We want to detect label overlap for the same identifiers, without discarding the link or mistaking another update of the paper for the status of that notice.

## Frame and selection

Use the last complete calendar quarter, July to September 2026 inclusive, by first publication date. Search Europe PMC MED separately for publication types Retraction Notice or Retraction of Publication, Expression of Concern, and Published Erratum. Select only notices with a DOI and a single explicit, numeric MED target PMID of the expected type, respectively Retraction of, Expression of concern for or Erratum for. Keep the sources and counts of failures. Use the first group if a sound record qualifies under multiple types, in the order above. Exclude notice DOIs found among the requested Crossref keys in the 16 preceding article lookup snapshots (examples/**/*follow.json). Exclude repeated notice DOIs assigned to different PMIDs. Within each group take at most 200 notices in ascending SHA-256 order of the lowercased notice DOI, breaking ties by PMID. This ceiling limits repeated external queries and is not a power calculation.

Get the corresponding target records by PMID. Exclude missing or self-referential target DOIs and target DOIs occurring among the preceding Crossref keys. Do not replace excluded records. Retain the notice and article PMIDs, relation rows, DOIs, publication dates and request evidence. Mark whether each original article appears in more than one retained pair. These are overlapping relationships, not necessarily independent observations. Earlier metadata, webpages or previous calendar samples outside those 16 queries are not a universal exclusion list.

## Comparisons

For these designated pairs use both DOI endpoints and both MED records as inputs to audit. This tests known pairs. It does not measure a discovery service or the speed of an editor. Retain the recorded directions and Crossref labels attached to the exact pair. Distinguish an article-side Crossref correction, any Crossref correction, any Crossref status (withdrawal, retraction, partial retraction or expression of concern), missing relations and unusable endpoints. Compare warnings on the article in general with the new cross_index_status warning for the exact counterpart. Validate every warning by a separate implementation of the comparison on the raw relationship arrays. Evaluate the association with the underlying PubMed XML using the original PMIDs in a separate request.

Report counts and exceptions for all three frames, including zeros. Keep selected pairs with missing Crossref information. Inspect unexpected labels in the named groups. No assumption that a provider with a more specific field is correct. Shared origins, incomplete records, single-target selection and the elapsed time between observations limit inference. The main correction workload and prior manual-visibility results are unaffected.
