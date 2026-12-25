# Release notes

## 0.5.0

- Added the offline locate command, an optional local text view and a bilingual selection tool. Supply titles and passages or reduced counts. Check term counts, positive ties and withheld choices, save selections and transfer them to desk.
- Added comparisons with earlier source coding for 339 searches in 90 news stories and with masked section links for 639 searches in 145 digests. Assignments are joined after scoring. Added a second implementation of the equations, a second HTML parser, paired outcomes, sensitivity groups and two linked inspection pages.
- Added readers for saved article HTML and a constrained JATS format. The JATS reader can show explicit references alongside the rankings and export citation coordinates. Tested paragraph recovery separately on 44 PLOS Biology Primers with 394 eligible queries.
- Reworked the local reports for smaller displays, keyboard navigation and bilingual reading. Bundled Inter and Lucide with their respective notices.
- Fixed a comparison across observations with missing URL or edition day. The companion count is now blank when that information is absent. Added an artificial grid with 6,300 expected comparisons and no observed data.
- Expanded the automated suite to 257 tests. Added 28 replay files covering synthetic, excerpt, section and Primer examples. Updated the source tables and the offline paper reproduction command.

## 0.4.0

- Added an offline bilingual form, input validation, passage-level quantity checks and a timeline of previously captured pages. Decimal values are compared only within the same quantity and unit.
- Added intake of saved news pages and exact wording checks with paragraph coordinates and nesting. The application retains uncertainty when notice dates conflict.
- Extended XML inspection with heading, relation, embedded DOI, prior-notice, PubMed identifier and title evidence. Added a first-page PDF action check with optional format and line-break diagnostics.
- Added repeated-notice and publication samples, a CC BY comparison with prior human observations, a year of digest references and multilayer regression checks. Preserved the direct-DOI definition for primary comparisons.
- Added `cross_index_status` for the same paper and notice, with exact input fields and addressable rows in the bilingual HTML report. Audited 595 additional pairs selected after fixing the rule.
- Added offline import of coded mentions, optional path checks, a linked coverage report and exact worksheet navigation. Compared 400 externally coded stories and 228 historical editorial prompts with later index results. Verified both sets of MED links against PubMed XML.
- Added a separate SQLite implementation for auditing selected links. Release artifacts contain 238 automated tests in the source tree and 319 deterministic output files in the replay.
- No editor or independent local coder is represented by these technical checks.

## 0.3.0

- A bilingual editorial worksheet links individual passages to multiple candidate notices and preserves missing lookups, date conflicts, notes and decisions.
- Local JATS extraction and article-only evaluation with pair-level and query-level ledgers.
- Review flags for updates to notices, differing labels and selected paper status relations.
- Publisher-derived references, a mixed article cohort, replay of the earlier calendar sample and a pinned component comparison.
- Publisher-source links in a bilingual comparison, an exploratory communication-journal sample and a separate title review with abstentions, inspection evidence and a comparison against article-only discovery.
- Review forms and an opt-in export of supported title links to specified editorial items. Separate XML check for 50 PLOS titles.
- Tighter DOI normalization, observation forms, batch validation and export checks.

## 0.2.0

- Calendar-window sampling and grouped DOI requests with individual fallback.
- Article-only discovery, route-specific evidence and a table for additional update types.
- Per-direction comparisons of six extraction rules.
- A separate list of DOI leads for notices lacking target PMIDs.
- Offline publisher anchor inspection and exact-pair joins with evidence codes.
- Expanded metadata, publisher observations and reproducibility checks.

## 0.1.0

Initial local pilot with date and known-pair input, offline reports, snapshot comparison and PubMed XML checks.
