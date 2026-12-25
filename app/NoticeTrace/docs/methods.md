# Measurement and limits

For the later checks see [passages and dated evidence](passage-workflow.md), [publisher destinations](destinations.md) and [the validation guide](validation.md).

## Inputs

In date mode, Europe PMC MED records with publication type Published Erratum supply the frame. The collector checks result counts and duplicate PMIDs on each search, keeps distinct notice-to-target PMID pairs, fetches the corresponding MED records and requests Crossref works for the union of valid DOIs. References embedded in free text do not add pairs. One notice can produce several pairs. The MED notice-side match follows from the sampling rule.

In pair mode the frame is an unordered set of distinct ordered article and notice DOI pairs. Each DOI must resolve to exactly one matching MED record for the MED checks to be assessed. The pair still receives Crossref checks if MED mapping fails. DOI normalization trims outer whitespace, decodes a DOI resolver URL path once, strips an info:doi/ or doi: prefix, and lowercases the remainder. Query strings and fragments are omitted for resolver URLs. A bare identifier is not URL-decoded. Punctuation is preserved. Quotes and backslashes are unsupported in the CSV query path. DOI checks are syntactic, and do not establish registration.

## Endpoint checks

| Record inspected | Europe PMC MED field and target | Crossref field and target |
| --- | --- | --- |
| Original article | Erratum in, notice PMID | updated-by, notice DOI |
| Correction notice | Erratum for, article PMID | update-to, article DOI |

The MED fields refer to entries of commentCorrectionList.commentCorrection with source MED. The Crossref relation type must be correction, erratum or corrigendum, case insensitive. The program considers every returned item in each specified array. It ignores titles, references, free text, generic relation fields, third-party web interfaces and notices published without distinct identifiers.

A match takes precedence over additional links or repeated targets. An expected target with a different explicit type is other_type. Other identifiable targets alone give other_target. The absence of a relevant relation in a retrieved record yields absent. An ambiguous identifier, missing target or missing type on the only candidate gives unresolved. A failed request, wrong returned DOI or invalid projected record gives unavailable. An exact match remains reportable even when another direction is missing. The Crossref pair class is unassessable if either side is unresolved or unavailable. Otherwise the two match indicators determine both, article_only, notice_only or neither.

The JSON projection preserves response URLs, timestamps, SHA-256 digests for successful response bytes and each observed target, type and source. The local acquisition cache stores full responses and can contain copyrighted material. Do not publish that cache. The compact projections suffice for replay, not for reconstructing original full responses. The comparison command sorts presentation fields by target, type and source. It compares article and notice PMIDs in date mode, or the normalized DOI pair in imported mode. Use the same selection criteria when interpreting changes.

## Interpretation

The two Crossref directions may be related through Crossmark processing. The MED records and PubMed XML share an upstream index. Agreement is a representation check. The two-day pilot is nested in 12 two-day windows. The publisher and article cohorts have different sampling units. See [the validation protocol and replay](validation.md).

For a fresh page check, run `python3 validation/review_sheet.py new.csv`. Inspect both URLs, verifying page identity. Fill in one of `direct`, `indexed`, `mention`, `indirect`, `not_seen` and `unknown` in a_code and n_code. Supply the supporting URLs, English notes, notice subject, subject URL, UTC timestamp such as 2026-12-22T05:00:00Z and a coder label. Optional translations use the _zh fields. Compare separate independently completed forms before adjudication. The generator produces no human observations. See [definitions and access limits](evaluation.md).

## Status review

The extra flag pass was designed after inspecting unexpected candidates. It leaves discovery and exact matches unchanged.

* `mixed_labels` requires a correction label and an explicit label outside the selected set for the same exact DOI pair across article updated-by and notice update-to. Multiple synonyms alone do not trigger it. Every implicated entry is retained.
* `cross_index_status` looks for a correction relation and a status relation from different indexes for exactly the same article and notice. It checks target, role and identifier, retaining all contributing fields. A paper with a correction and a separate retraction need not trigger this flag. See [definitions and cases](status.md).
* `notice_update` uses a notice's own updated-by array or a MED notice-side Erratum in, Update in or status relation. A self-referential update can be informative here. It does not supply an original paper DOI.
* `article_status` checks the article's updated-by for retraction, withdrawal, expression_of_concern, partial_retraction, removal and reinstatement. Selected MED indicators for either role are Retraction in, Partial retraction in, Expression of concern in and Republished in.

The flag log records the object, field, one-based array position, type, target and source. Source MED uses a PMID. Crossref uses a DOI. These flags do not establish whether the notice is current. A paper without a correction candidate has no pair to flag. See other_updates.csv for non-correction Crossref labels on all query articles. The program does not recursively follow chains or adjudicate differences.

## Replaying and collecting

Follow looks up exact article DOIs, accepts a unique MED record before traversing its numeric Erratum in links, and adds distinct qualifying non-self updated-by DOI targets. It retrieves the notice records separately, including a second DOI query to expose ambiguous MED mappings. It preserves every seed, including zero hits. Only the article list enters the initial search. Notice identifiers later recovered from the indexes are needed to resolve the other endpoint. Check the archived logs for request order and reuse. A failed European search terminates the collection. Retry with the same cache to resume or an empty cache to request fresh observations. An unusable Crossref record remains flagged.

The XML importer covers unqualified JATS article/front/article-meta structures. It requires article-type correction, a unique DOI and explicit related-article elements of type corrected-article with an xlink:href. Complete digital publication dates are used when unambiguous. Unsupported, unreadable or partial files appear in documents.csv. There is no matching on titles or body text. Use local XML from trusted sources. This is a narrow parser, not a general XML validator.
