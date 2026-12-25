# Archived data and reuse

Collected 22 December 2026 UTC. Each request has a time, URL and status. SHA-256 values refer to the response bytes read by the collector. The examples contain only selected bibliographic fields. Full API response caches are excluded. These are historical snapshots and should not serve as current status checks.

## May pilot (nested in the calendar sample)

The query `PUB_TYPE:"Published Erratum" AND FIRST_PDATE:[2024-05-06 TO 2024-05-07] AND SRC:MED` returned 111 notice records. Among these, 110 contained a MED target PMID, each pointing to a distinct original record. PMID 38745876 lacked a structured target PMID. No attempts were made to complete it from text. The [notice](https://pubmed.ncbi.nlm.nih.gov/38745876/) supplies a DOI in prose.

[Europe PMC](https://europepmc.org/RestfulWebService) provides MED data. PubMed metadata courtesy of the U.S. National Library of Medicine. No endorsement implied. See [NCBI policies](https://www.ncbi.nlm.nih.gov/home/about/policies/) and [NLM's errata policy](https://www.nlm.nih.gov/bsd/policy/errata.html). The separate PubMed XML projection was obtained through EFetch. Run `python3 validation/pubmed_check.py --fetch --evidence fresh.json` to obtain a new projection for the original PMID list. No abstract, full text or author list is distributed.

[Crossref](https://www.crossref.org/documentation/retrieve-metadata/) supplied work identifiers and update metadata through the REST API. Read [Registering updates](https://www.crossref.org/documentation/register-maintain-records/maintaining-your-metadata/registering-updates/) for the distinction between registered update metadata and its display.

## Imported pairs

W. Hepkema (2026-07-02), [Data for: “The limited communication of corrections to users of scholarly platforms”](https://doi.org/10.5281/zenodo.21133475), Zenodo, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The DOI pairs in external.csv and external.json and their derivatives in seeds.txt and follow.json are a derivative subset. Use the same attribution for their reuse. No endorsement implied.

The script `validation/external_sample.py` verifies the upstream file checksum. It selects updated_paper_doi and correction_DOI, trims and lowercases both, deduplicates, sorts 3,177 pairs by the SHA-256 digest of article DOI, one tab, then notice DOI in UTF-8 and takes the first 32. It regenerates external.csv. The sample has new API observations and excludes the source study's visibility judgements. Its Crossref-based selection precludes an independent estimate of Crossref coverage. Four pairs lack at least one unique MED mapping. One pair points both ways in Crossref with type addendum. The three-type mapping used by this software does not include addendum.

## Reproduction

Run the README commands. The archived outcomes and hashes are in `validation/expected.json`. The first-entry comparison uses the original order in the snapshot, which the service may change. The exact matcher inspects all entries. The comparison with a literal correction filter varies only the accepted relation type. These are rule comparisons, not competing products or estimates of reader behaviour.


## Version 0.2 additions

See [evaluation.md](evaluation.md) for the December 22, 2026 observations, sampling windows, selection code and reuse limits. The calendar and follow files retain the same fields as the pilot and add batch query provenance. Article seeds beyond the selected 32 are three deliberately chosen pilot cases and two SoftwareX papers. Publisher observations consist of original analytical coding, minimal href evidence, HTTP response details and links to sources. The raw HTML, copyrighted third-party text and full service caches are excluded. Content can change or become unavailable. Do not treat a stored status as a current result.

## Version 0.3 additions

The [publisher design](publisher-protocol.md) and [article cohort design](cohort-protocol.md) were local plans. The retrieval projections and reference lists are described in [validation.md](validation.md). The proofs of concept use public bibliographic identifiers and no participant records. The acquisition cache was kept outside this distribution.

- [PLOS Search and XML](https://api.plos.org/text-and-data-mining.html) supplied publication dates, identifiers and relations. See [PLOS content licences](https://journals.plos.org/plosone/s/content-license).
- [eLife public resources](https://github.com/elifesciences/developer-resources) supplied the other listing and XML. See [eLife's terms](https://elifesciences.org/terms) for publication context. For each paper follow its recorded DOI and XML URL for the source, author credits and article-specific terms.
- The *_xml directories contain re-serialized projections of selected article-meta elements only. All other sections, publication text, names, captions and images are omitted. A fragment's digest differs from the full-response digest in the acquisition ledger. These are not complete or DTD-valid documents. Use the corresponding JSON observation, in order starting at 001, to resolve source, date and original digest.
- The [examples of published items](editorial.md) give links for all three source uses. Only original locators and analytical notes are distributed. The links can change. The worksheet contains no reader or journalist responses.
- [citecheck 0.2.0](https://github.com/hyeonjoong/citecheck/tree/f7f167e2a138a414a05254deff75e72b1981d89a), hyeonjoong, MIT. We report derived DOI classifications for a pinned component. Third-party code is not bundled. The archived comparison cannot substitute for a complete run of that software.
- The MIT proposal for the package covers its original code and documentation. This distribution does not assign a blanket licence to third-party data, metadata or pages. Preserve the original source, date and credit when reusing individual projections and consult the provider's terms.

## Communication and publishing examples

The [communication selection](communication-protocol.md) retains only case identifiers, DOI pairs, publisher URLs, format and date. Indexed publisher pages and PDFs established the initial associations. The later [title exercise](title-screen.md) uses [Crossref bibliographic metadata](https://www.crossref.org/documentation/retrieve-metadata/rest-api/), including titles and subtitles. Its separate inspection file contains original assessment labels and navigational links. Crossref supplied the journal catalogue records. The publication text and full indexed pages are excluded. Preserve provider attribution and consult article-specific terms. For the optional PDF comparison, validation/versions.json records derived facts and file identifiers from the two publisher supplements. Neither PDF is included.

The [two-journal title diagnostic](closed-check.md) uses original PLOS bibliographic titles, DOI, year and journal from PLOS Search with queries, retrieval times and source digests stored in examples/cohort/screen/sources.json. Follow each DOI for article credits and the publication-specific terms. The three checklist prompts for the communication title demonstration are original example questions. They do not describe observed editorial actions.

The separate [inspection of unpaired entries](abstentions.md) records links, identifiers and analytical descriptions. Only existing public indexed material was evaluated. Native publisher pages are excluded.

## Version 0.4 additions

- **Previously observed publisher visibility.** Adapted from W. Hepkema (2026), [Data for “The limited communication of corrections to users of scholarly platforms”](https://doi.org/10.5281/zenodo.21133475), Zenodo, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We selected the original and notice DOI, publication-year field for the correction, Crossref label and publisher observation. We normalized and sorted the identifiers. The original publisher code is preserved. Counts, overlap flags and later lookups are new. Full source CSV SHA-256 equals `22d9b1569451b3db218ee89c19f50adf7a4f2a3b3d6c9cae06e5ffd287056efe`. See [companion paper](https://doi.org/10.1002/leap.2103), examples/visibility/ and validation/visibility_input.py. The other researchers did not evaluate this software.
- **Publisher observations.** Source URLs, DOI and PMID metadata, titles, date information, types, button destinations, small XML projections, measured coordinates and checksums were derived from the journal and index records listed in the individual ledgers. Files in frontiers, replication, challenge, repeated, identifiers and pathways omit full article bodies, full PDFs and full web pages. Altered-input tests are constructed in memory. See [the destination guide](destinations.md).
- **News reports.** The news, captions, digest, archive and phrases examples retain source URLs, dates, locators, minimal query strings, identifiers and derived counts. The archived series comes from the Internet Archive Wayback Machine. Use the manifest for capture timestamps, the CDX query and receipts for selection, and the source pages to evaluate interpretation. The sitemap study comes from [Muser Press](https://www.muser.press/). See [the plan](digest-plan.md), [the case inputs](../examples/news/) and [the observation ledger](../examples/phrases/inspection.csv).
- **Status labels.** The `status` and `status_frame` data use [Europe PMC](https://europepmc.org/RestfulWebService), [Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) and [NCBI PubMed](https://pubmed.ncbi.nlm.nih.gov/). See [selection and attribution](status.md) for the reused sampling list, relation fields, type categories, literal title cues, returned identifiers and access dates. The records contain bibliographic projections. No full titles from the new title queries, abstracts or publisher pages are required.
- **Provenance boundary.** Original content remains subject to the source terms and applicable rights. The proposed code licence does not relicense third-party text, datasets, software or web content. No raw response cache, reviewer result files or editor performance observations are supplied. See [validation](validation.md) for dependencies and the limits of reinspection. Do not publish private worksheets or participant records with the repository.
- **Post hoc figure leads.** Aggregate readings and the recorded version of the two picture comparisons are attributed in [visual-check.md](visual-check.md). The numerical summary is derived from the 2025 Bourhis et al. source data (Nature Communications 16, 8131, https://doi.org/10.1038/s41467-025-63093-y, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). The images themselves are excluded.

## Published editorial prompts

[Source and re-use notes](editorial-prompts.md) and [the accompanying notice](../examples/prompts/NOTICE.txt) apply to Figure 3A–C, supplementary Table S19 and projections used in the inspection view.

Ursić L, Vitlov N, Paloš AP, Marušić SL, Marušić A, Čudina K (2026).
How authors react to editorial prompts about corrections to cited literature: a cross-sectional study.
Open Science Framework, data files of 22 January 2026, https://osf.io/mw3uh/
Study article https://doi.org/10.1002/leap.2073

The adapted data are licensed under Creative Commons Attribution-ShareAlike 4.0 International, https://creativecommons.org/licenses/by-sa/4.0/. We retained cited-paper and notice DOI fields, normalized, excluded a non-DOI target and a self-link, reordered, de-duplicated, counted repeated pairs and compared the result with later index records. Original study decision fields were summarized in aggregate. No endorsement is implied.

This notice accompanies the OSF-derived information in origins.txt, reference.csv, frequencies.csv, different.csv, prompt_pairs.csv and prompt_methods.csv, and adaptations of that information in summaries and displays. The related lookup records retain their respective providers' terms. Neither the original manuscripts nor their authors' responses are reproduced. The code licence does not replace these terms. See docs/editorial-prompts.md and docs/data.md.

## Previously coded news stories

The [coding projection](../examples/mentions/NOTICE.txt) retains story identifiers, dates, source identifiers, outlets and two codes from [Fleerackers et al. (2022), Harvard Dataverse v2.1](https://doi.org/10.7910/DVN/WNDOFL), CC0 1.0. The new Crossref, Europe PMC and PubMed XML observations are separate. See [scope, terms and verification](coded-mentions.md). Neither the original news content nor any Altmetric export is distributed.

## Within-story retrieval in 0.5

The [excerpt notice](../examples/passages/NOTICE.txt) explains the additional local use of the original MentionExcerpt field and the CC0 data provenance. The [digest notice](../examples/sections/NOTICE.txt) identifies the associated source pages and Crossref title records. The two sets retain counts, identifiers and bibliographic titles. No news paragraphs are reproduced. Term counts may still disclose title words present in an excerpt. Consult the [methods and release limits](passage-retrieval.md) before reuse. Starter CSVs and all inputs to validation/value_check.py are artificial and excluded from observed comparisons.

### Citation positions in Primers

[Article credits and reuse terms](../examples/primers/NOTICE.txt) identify all 44 source articles in PLOS Biology. The licensed derivatives include bibliographic fields, paragraph identifiers, reduced title-term counts and citation positions. Keep the credit file with any redistribution of these derivatives. The reference titles, document identifiers and derived frequencies can reveal what an author wrote about. Full text, illustrations and original XML are excluded. The Crossref and Europe PMC lookup is separate. See [the collection and test procedure](passage-retrieval.md#publisher-xml) and [analysis plan](primer-plan.txt).
