# Reproducing version 0.5.0

Observations were retrieved on 22 December 2026 UTC. Use Python 3.9 or later. Run from the source root following the [README](../README.md). Replay reads metadata projections without full web responses. Publication dates, retrieval times and change dates have different meanings. Results describe these frozen inputs.

## Interpretation of version 0.4

Run the full offline block in the [README](../README.md). The first three verifiers retain the earlier designs. The additional checks are listed here in the order needed for interpretation. These are separate, sometimes overlapping samples. The outputs are descriptive. Corrections absent from the specified pairs can still be relevant. A changed index record does not date a newsroom edit.

| Question | Script under validation/ | Data in examples/ |
| --- | --- | --- |
| Do the genre checks transfer to other journals? | verify_v4.py | frontiers, replication, challenge |
| Are the archived dates and identifier checks recoverable? | extra_checks.py | archive, identifiers |
| What happens when two notices share a PMID? | repeat_check.py | repeated |
| Is the embedded field directly available elsewhere? | portability.py | publisher |
| Do title, link and embedded DOI support the same target? | pathways_check.py | pathways |
| What link lies over each printed word? | geometry_check.py, line_check.py | pathways |
| Can the 145-page queue be recovered? | digest_check.py | digest |
| Which dated evidence and strings can be localized? | phrase_check.py | phrases |
| Do older manually marked papers have several targets? | visibility_check.py | visibility |
| Do indexes record different types for the same two identifiers? | status_check.py | [status and status_frame](status.md) |
| What can be checked beyond two figure captions? | visual_check.py | [visual](visual-check.md) |
| Do SQL joins give the same targets and routes? | sql_check.py | 16 initial discovery snapshots |

### Manual observations and output granularity

The [external comparison](visibility-plan.md) retains one reference DOI pair per paper, separately from its previously published visibility code. The full source has 3,177 papers. It includes the earlier 32-paper exercise. Of 153 marked as having multiple visible notices, 133 produced at least two distinct index targets, including 128 of 148 after removing prior inputs. A plain affirmative code does not identify the number of notices. Correctly counting targets does not verify all identities. These prior observations were made by researchers in a different study. No local independent human recoding or editor performance data are included.

Both Crossref routines warned on the same 3,168 papers. The pinned component was designed to emit one warning per kind. The unmodified classifier and the full set recovered 3,073 and 3,163 specified pairs respectively. Reversing the stored arrays changed 219 of the 222 multi-target choices. This is a comparison of one component on the same fields. It says nothing about the overall quality of bibliography checkers.

The post hoc SQL check reads seed identifiers and the original projected arrays, with no imports from the package. It checks every article, target and route against the stored discovery rows. Across 16 snapshots the software and SQL agree on the 4,910 candidate pairs for 6,301 query inputs, counting overlapping frames separately. For a limit of two distinct Crossref targets per paper, the external set gives 3,162 specified hits among 3,390 candidates. Retaining all 3,397 candidates gives one further hit. The resulting additional seven are a count of records, not time. See sql_totals.json. The SQL assumes DOI strings already projected from these specific services.

### Links, projections and observations

[The initial genre study](frontiers-plan.md), [the three-journal check](genre-plan.md), [the 2021 diagnostic](diagnostic-plan.md) and [the repeated-notice exercise](repeat-plan.md) document the selection. The first three include 50, 112 and 180 documents, respectively. The last adds 66 selected using MED. They have different inclusion rules. The 430 altered inputs run in memory are not counted as publications. The separately frozen direct-DOI definition is preserved. The later additional PMID alias can be compared with [the earlier implementation](../validation/before_alias.py). See [the XML and PDF guide](destinations.md).

The [news-first plan](digest-plan.md) gives the year and page-pattern selection. The digest and archive samples are purposive. A browser and the standard library agreed on a sequence of 865 resolver anchors and, in a separate story, on 136 historical probe counts. For 25 candidates from the digests, the record of the subject of change is exploratory. Four could not be resolved. The 10 exact phrase pairs were supplied after source inspection. The distinction between the two wording examples can be checked in [the passage workflow](passage-workflow.md). News text, private decisions and image versions are not in these projections.

### Repeating a browser check

The offline reports have also been exercised in Chromium using Playwright. Install Playwright in a separate Node environment for the optional checks. Substitute the full executable path in BROWSER. The example assumes an earlier replay to regenerated/. The browser scripts create disposable test data. Do not merge these with observations.

```sh
node validation/trace_browser.cjs regenerated/timeline/trace.html trace-proof "$BROWSER"
node validation/targets_browser.cjs regenerated/frontiers_xml/target_checks.html regenerated/replication_xml/target_checks.html targets-proof "$BROWSER"
node validation/history_browser.cjs regenerated history-proof "$BROWSER"
node validation/pdf_browser.cjs regenerated pdf-proof "$BROWSER"
node validation/entry_browser.cjs regenerated/entry.html entry-proof "$(command -v python3)" "$BROWSER"
```

For the two historical comparisons, regenerate the supplementary displays first. These two checks use the supplied case records in both languages. They require no external pages, downloads or user data.

```sh
python3 validation/reproduce_paper.py --out displays
node validation/prompt_browser.cjs displays "$BROWSER"
node validation/mentions_browser.cjs displays "$BROWSER"
```

The first browser script checks six lookup rules, 196 specified pairs and six extra candidates at nine viewport widths. The second checks 674 coding rows, 467 paths into the worksheet, the four unlinked cases and the treatment of unsupplied HTML, with ten viewport widths. Both stop on unexpected web requests. These are functional checks, separate from observation of editors using the software.

The tests check interface state, downloads and local restoration. Pixel rendering of native controls may differ by browser. The separate archive_dom, digest_browser, dom_check and phrase_browser scripts measure the original saved pages. Those HTML collections are not distributed. Data files preserve the measurements and digests. A browser comparison is not a report of human use.

## Files and questions for the original studies

| Question | Input in examples | Output in the replay directory |
| --- | --- | --- |
| Do four index fields identify the intended counterpart? | calendar2024.json | calendar2024/pairs.csv and sensitivity.csv |
| Can the notices be rediscovered from the article DOI list? | calendar_discovery and publisher | calendar_discovery_scores and discovery_scores |
| How many alerts arise without selecting on a notice? | cohort | cohort_scores/workload.csv and additional.csv |
| Where do the six communication journals lose links? | communication | communication_scores/comparison.html and communication_pairs/pairs.csv |
| Do titles suggest other pairs to check? | titles | titles/leads.html, titles/title_review.csv and title_follow |
| Which reviewed leads apply to a publication checklist? | titles/checklist.csv and inspection.csv | titles/events.csv and checklist/desk.html |
| Can the title rule match the two-journal list? | cohort/screen/catalogue.csv and notices_xml | closed/title_review.csv and validation/closed_titles.py |
| What did both routes miss in the five journals? | abstentions | residual_scores/comparison.html |
| Which candidates carry other update evidence? | calendar_discovery/follow.json | calendar_discovery/review_flags.csv and report.html |
| What do individual publisher pages show? | publisher_review.csv and publisher_anchors.json | publisher/review.html and the archived evidence |
| Which passage and which dates are involved? | editorial | desk/desk.html and queue.csv |

The [calendar and page review](evaluation.md) documents the original sampling and coding. The May pilot and 26-pair checks are nested in the 846-pair calendar frame. The earlier demonstration from a separate set of 37 input articles remains in follow.json. Its results are not part of the publisher sample. The two directions in the same database are not independent measurements.

## Entry points

```sh
python3 validation/verify_v3.py
python3 validation/title_check.py
python3 validation/closed_titles.py
python3 validation/communication_cases.py selected.csv
python3 validation/replay.py --out regenerated
python3 validation/figure_data.py counts.csv
python3 validation/compare_citecheck.py
```

The first command reconstructs the sampling lists and expected pairs, checks identifiers, dates, 185 input digests and the article-only discovery ledger, and recomputes the study counts. A separate Python pass scans projected MED identifiers and Crossref fields without using the production rule flags. The next commands recheck the title study and rebuild [the communication list](../examples/communication/evidence.csv). The replay command exercises the CLI. Each file in *_scores has a defined unit. Reference rows use a DOI pair. Additional rows are other pairs for the queried papers. Workload rows use one original DOI, including papers with zero hits. In summary.json the fields med_unique and cr_usable_inputs count queries. crossref_usable counts assessable reference pairs. The discovery outputs discovery and calendar_discovery contain all candidates.

## Reference construction and counts

1. The 2024 frame was indexed through Europe PMC MED. The 846 selected DOI pairs led to 846 queries, 881 returned pairs and 878 distinct notices. All 846 reference pairs were recovered through MED and 749 through Crossref. The 35 additional links comprise 32 found on both routes, two only on MED and one only on Crossref. Separate checks found reciprocal support in MED for 34 and in Crossref for 33. These checks do not establish that a notice remains in force. The PubMed XML test on the initial frame checks the same upstream information through a different parser.
2. The [publisher design](publisher-protocol.md) used 1,110 PLOS correction listings and 30 eLife listings. The local selection rule yielded 63 PLOS notices across 14 titles and 30 eLife notices. Each contained one explicit target, no earlier pair was excluded and 93 unique articles remained. All 93 XML publication dates matched the listings. All reference pairs were recovered on Crossref. Of 79 retrieved through both indexes, 50 were PLOS and 29 eLife. Thirteen PLOS article DOIs had no matching MED record and one eLife DOI had two records. All four additional candidates had the queried article as a target in publisher XML. This last check was performed after discovery.
3. The [cohort](cohort-protocol.md) covers all 975 research articles returned for two titles in 2023–2025. The 50 correction documents listed for 2023 through 21 December 2026 each had one target and 25 targets fell in the article frame. The 25 alerts matched exactly. The 950 other articles had no retrieved candidate. Only four of 310 PLOS Climate DOIs and all 665 PLOS Digital Health DOIs had unique MED mappings. The seven climate notices were found only on Crossref. The 18 digital health notices were found via both routes. Eight article identifiers were shared with the publisher exercise and one with the calendar exercise. Removing previously used articles leaves 966 and 16 matched pairs, 12 via both routes and four via Crossref only. No pooling or claims about unobserved corrections are appropriate.
4. The [communication examples](communication-protocol.md) use 22 notices that identify 28 distinct articles. One notice refers to seven papers. The article-only search returned eight links, four each from Digital Journalism and Journalism Studies. None of the papers had MED records. Single-record Crossref requests for all 50 distinct DOIs succeeded, with no typed association in either direction for the 20 remaining pairs. Dropping the one joint notice leaves eight matches among 21 pairs. The list is purposive and unsuitable for estimating coverage across journals. Evidence was recorded with AI assistance.

A separate [title study](title-screen.md) examined 11,921 records in the six journals and five additional titles. It keeps suggestions separate from formal links and records the review of publisher evidence separately from the discovery calculation. It does not change the Figure 3 counts. A post hoc [closed-list check](closed-check.md) on the same two PLOS journals tested all 50 XML targets with title-only proposals. The 25 targets in the list were proposed exactly. The other 25 were not proposed. No update fields or document types entered the matcher.

The [post hoc inspection of eight unpaired records](abstentions.md) with no matching update field identified ten additional target–notice links in five notices, including a corrigendum as one target. None was returned by a new query on the ten target DOIs. The title and page interpretations are unblinded.

Sample definition, subject, publication period, metadata sharing and unequal observation windows all affect these comparisons. Combining the two indexes returned the same number of reference links as the better individual source in each sample. Coverage outside the supplied relation types and identifiers is unknown.

## Granularity comparison

The post hoc comparison runs the unmodified [citecheck 0.2.0 update classifier](https://github.com/hyeonjoong/citecheck/blob/f7f167e2a138a414a05254deff75e72b1981d89a/citecheck/core.py) on the same DOI and updated-by arrays in the same order as the Crossref route of NoticeTrace. We retained the correction code and the optional notice DOI. citecheck reports one item for that code per paper. Neither full bibliographic checking, retraction-priority logic in the calling code, title analysis, matching on other databases nor the final user-facing report is evaluated. The component is private and version-specific. No product performance ranking is implied.

In the order calendar, publisher XML, article cohort and communication cases, all four sets gave the same alert-paper membership. The Crossref arm retained 782, 97, 25 and 8 distinct links compared with 749, 93, 25 and 8 in the classifier output. On the specified reference pairs the counts were 749 versus 732, 93 versus 90, 25 versus 25, and 8 versus 8. For each difference the classifier returned another candidate on the same paper. The comparator implements a different output policy. The comparison uses only a retained identifier projection by default. To rerun the external routine, provide a trusted checkout with LF endings at commit f7f167e2a138a414a05254deff75e72b1981d89a.

```sh
python3 validation/compare_citecheck.py --checkout ../citecheck
```

The optional check verifies the hashes of the four imported Python files before invoking _classify_updates. No external package is required for the ordinary reproduction. In an artificial diagnostic the publisher targets were shifted one position in sorted article order. All 93 mismatches satisfied the any-target check, while zero were retrieved as exact pairs. This is a stress test of identity logic. These fabricated permutations are never included among observed rows.

## Status review and page examples

The post hoc filters marked nine of the 881 returned pairs in the calendar replay. Seven had paper status evidence, two had updates to the notice and one of the seven had differing labels on the same link. Search for withdrawal to inspect [the duplicate corrigendum](https://doi.org/10.1016/j.csbj.2024.10.024), [the withdrawal](https://pubmed.ncbi.nlm.nih.gov/39802210/) and [the other notice](https://doi.org/10.1016/j.csbj.2024.11.008). For a mixed label search for 10.1016/j.heliyon.2026.e44548. Its metadata carry erratum and retraction labels from different sources. No inference about the actual status is made from these labels alone. Flags were derived after case inspection. Their sensitivity has not been tested on a new set of flagged papers.

For the web example, compare [the landing page](https://hsag.co.za/index.php/hsag/article/view/2621) with [the full HTML](https://hsag.co.za/index.php/hsag/article/view/2621/4632). The recorded views yielded different link evidence. See the archive for dates and scope. Page review used AI assistance with no independent human coding.

## Live repetition

Live service contents may change. New directories protect prior results. The XML projection command checks each original response digest and verifies that reducing metadata does not change the parser's output. Full sources are never needed for ordinary replay.

```sh
python3 validation/publisher_sample.py --cache cache-pub --out selected.json
python3 validation/prepare_reference.py selected.json --out ref-new
python3 validation/project_xml.py selected.json --cache cache-pub --out projected
noticetrace follow ref-new/origins.txt --cache cache-lookup --out found.json
noticetrace evaluate found.json ref-new/reference.csv --out out-found
python3 validation/article_cohort.py --cache cache-pub --out new-cohort
noticetrace follow new-cohort/origins.txt --cache cache-cohort --out alert.json
noticetrace evaluate alert.json new-cohort/reference.csv --out out-alert
python3 validation/calendar_inputs.py new-calendar
noticetrace follow new-calendar/origins.txt --cache cache-cal --out rediscovery.json
noticetrace evaluate rediscovery.json new-calendar/reference.csv --out out-rediscovery
```

## Within-story retrieval

The [retrieval guide](passage-retrieval.md) specifies inputs, scoring, missingness and disclosure limits. The local plans in passage-plan.txt, section-plan.txt and primer-plan.txt document information visible before ranking. Start with validation/passage_check.py, validation/section_check.py and validation/primer_check.py. They reconstruct the primary and secondary counts in Table 4 and Tables S22–S23 and S26. Use validation/passage_views.py --out references to inspect linked assignments. The views explicitly join the supplied references after the calculations. Replays from counts have no reference key. When processing an original JATS article, the software reads explicit citation locations in a separate pass after ranking. The verified input digest ties the two passes to the same file.

The value checker reads no sampled records. It tests expected results on a controlled matrix including unknown editions, absent notices, conflicting dates, leap-day intervals, order reversals and equality of decimal values. The [plan](value-plan.txt) describes two input changes after the initial run. Its expected and observed row counts are separate from editorial data. Run python3 validation/value_check.py for Table S24.

The nineteenth article lookup is the Primer sample described in Table S26. The ranking uses 406 reference titles. Of these, 394 have a mapped paragraph with a choice of alternatives. All 406 queries remain in the audit. Crossref supplied 402 usable records, two HTTP 404 responses and two HTTP 200 responses for other identifiers. The [exception ledger](../examples/primers/exceptions.json) preserves the four requests, the two different returned identifiers and their response digests. The digest connects the retained projection to a local response, which is excluded from the archive. The check cannot re-read an absent payload. No substitute DOI is used. MED returned a unique record for 381 queries. SQLite reconstructed 12 notice pairs, including ten in both routes. These projected fields are the same inputs as the original lookup. This test checks implementation agreement only.

## Engineering checks

The Python suite contains 257 offline tests including mocked providers and artificial failures. In a run with coverage.py 7.18.0 under CPython 3.12.16, 3,378 of 3,378 Python statements and 1,362 of 1,362 branches in src/noticetrace were exercised. This excludes JavaScript, the validation helpers, live services and the quality of editorial judgements. See validation/coverage.json. To repeat from the source tree with PYTHONPATH configured, run python3 -m coverage run --branch --source=src/noticetrace -m unittest discover -s tests followed by python3 -m coverage report. CLI and distribution runs used CPython 3.9.6 and 3.12.16 on macOS 27.4. The CI workflow is a specification, not evidence of a successful hosted run.

Supplementary Table S25 reports the local title comparison in validation/scale.json, with 12 runs in alternating order per size, one warm-up per method and a separate allocation pass. The time difference is local to that workload and environment. The next command measures a different operation, including interpreter startup and report generation for 846 calendar pairs. The earlier validation/timing.json and timing_repeat.json files concern version 0.3.0.

```sh
python3 validation/time_replay.py --out local-times.json
```

The optional browser check needs Node.js and Playwright. With the three-item demonstration and a Chromium browser it checks filtering, narrow screens, export, restore, refusal of a mismatched progress file and the absence of external requests. The browser harness enters artificial notes solely to test serialization. It captures the unedited English card first. The proof directory contains these test exports.

```sh
node validation/browser.cjs regenerated/desk/desk.html proof
```

The article artwork can be built with the [paper scripts](../paper/README.md) included in this repository. Their README covers study_data.py, artwork.py, the figure data and the original interface capture. The older validation/figure_data.py extracts selected legacy comparisons. These optional tools are separate from the runtime. All examples were reviewed computationally. No newsroom adoption, productivity change or human agreement was measured.

## A separate editorial-record replay

The seventeenth search starts with cited-paper identifiers from earlier editorial prompts. The [protocol, exclusions and terms](editorial-prompts.md) distinguish 186 cited DOIs, 196 ordered pairs and 228 eligible prompts. Crossref retrieved 182 candidates and MED retrieved 161. The union returned 185 candidates, including 179 specified pairs. Separately written SQL checks the same routes from the saved inputs. This exercise is outside the earlier 16-search totals. It does not establish the effect on an editor's decisions.

    python3 validation/prompt_check.py

This offline check uses the same PYTHONPATH setup as above. Use the optional --source and --checkout arguments in the linked instructions to verify the comparator and published observations directly.

## Historical coding of news and later source lookup

The [eighteenth lookup](coded-mentions.md) uses 451 distinct DOI forms from 400 previously coded stories. Of the 23 candidates, four concern study mentions with no recorded link. All four are also absent from the pool of identifiers obtained from the positive link codes. The check compares story counts, DOI pairs and two separate PubMed XML projections. These counts are outside the earlier lookup totals. Study identifiers were supplied externally. The software does not infer unlinked research from news prose.

    python3 validation/mentions_check.py

The default check is offline. Downloading the original public file is optional for an additional source check. See the linked protocol for source hashes, XML and the scope of the original link coding.
