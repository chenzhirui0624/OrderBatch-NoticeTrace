# Rebuild the data behind the paper

From the repository root use Python 3.9 or later. Choose unused output paths. This runs offline and leaves the distributed observations intact.

    python3 validation/reproduce_paper.py --out displays

This command verifies 48 saved digests for four main result tables, display data, the study summary, increment analysis, SQLite comparison, map counts and both status exercises, historical prompts, coded news and three separate passage retrieval tasks. Open displays/excerpts.html, displays/sections.html and displays/primers.html for Table 4 and Tables S22–S23 and S26. See [retrieval checks](../docs/passage-retrieval.md) for the role of the reference keys. It then builds an interactive English version of Table S18 in displays/label_view.html and a linked audit of the 595 known pairs. Open displays/editorial.html for the Table S19 exercise on 196 pairs drawn from 228 records. Open displays/mentions/coverage.html for Table S20 and select any eligible row to open its worksheet. See [source coverage](../docs/coded-mentions.md) and [study source and terms](../docs/editorial-prompts.md). It uses the files in [examples](../examples/) and [validation](../validation/) and checks the contents against expected.json. HTML and rendered PDFs are not included in the reference digests. The exported SHA256SUMS includes the local HTML.

Run the optional second command from the repository root to recreate every interface, screen capture input and numerical comparison in the standard replay. This is separate from the 48 display files.

    export PYTHONPATH="$PWD/src"
    python3 validation/replay.py --out out-paper

For the optional rendering steps below, run commands from paper/. Figure scripts are case-specific. See the [main README](../README.md), [data terms and source notes](../docs/data.md), [order comparison](increment_plan.md) and [status interpretation](../docs/status.md) before reuse. No full publisher pages, confidential responses, proprietary fonts or source articles are distributed. The core checks require neither JavaScript nor plotting packages.

## Figures 1 and 3–6

Figure 6 uses published assignments in 90 stories, term counts for F073, 145 sets of masked section queries and 44 PLOS Biology Primers. Figure_6_outlets.csv, Figure_6_detail.csv, Figure_6_sections.csv and Figure_6_documents.csv describe the panels. In panel D each of the 279 records represents a document, sorted within its own collection. See Table_4.csv for the six method and collection combinations. The Navigation files support the first-page PDF analysis and HTML evidence in S1 section 5. Navigation_checks.pdf is a working diagnostic displayed outside the submitted figure series.

    python3 artwork.py ../displays/tables/study.json output fonts

Use ReportLab 4.4.10 and the supplied optical cuts of Inter and IBM Plex Mono. Provenance and OFL 1.1 licences are in fonts/. Check label fit if substituting fonts. The output consists of five vector PDFs with embedded text. Figure 1 is a schematic of the actual operations and a worked join. Figures 3–6 use the stored observations. The layout includes case-specific labels and assumes the recorded sample design. It is not a generic plotting API.

## Figure 2 and the optional video

    node ../validation/trace_browser.cjs ../out-paper/timeline/trace.html captures "$BROWSER"
    node screencast.cjs ../out-paper demo "$BROWSER" "$FFMPEG"

Use Node.js with Playwright 1.59.1, the full path of a Chromium-family browser in BROWSER and FFmpeg with libx264 in FFMPEG. The browser recorded here was Microsoft Edge 159.0.4402.72. Figure 2 is a browser screenshot of the actual page before entry of test values. The script runs offline. Native controls, font metrics and antialiasing can differ across platforms. No reference paper graphic is incorporated.

The movie uses 22 timed steps, 3,048 frames over 127 seconds, 24 fps and no audio. It includes an illustrative action and a pointer overlay. The demonstration directory contains test exports. Do not interpret these as editorial responses. video_cues.json contains the sequence and Video_1.srt the timecoded text. The still and MP4 are supplied separately from this source repository.

## Optional visual abstract and workbook

    python3 overview.py ../out-paper/timeline/comparisons.csv ga

The same ReportLab installation and local fonts generate a vector PDF on a 2.5 to 1 canvas. The source binds two dated pairs to selected values in the story. The date positions encode order, with elapsed days printed between them. The diagram is an optional separate file. The corresponding PDF and caption are distributed separately.

From this source directory, the companion spreadsheet can be rebuilt in an environment with Node.js and @oai/artifact-tool 2.8.266.

    node figure.mjs ../displays/tables/study.json source-data.xlsx

The workbook is an optional inspection aid in the companion materials. Its 17 native charts are secondary reading aids. On Documents, each of 279 rows contributes a fraction and an indicator that all queries matched. The summary distinguishes the fraction of queries that match, the mean of the document fractions, and the proportion of documents with a perfect match. The numbered submission figures are supplied separately. No workbook dependency is required for the paper's analyses or the command-line software. The exported CSV files are the portable inputs.

## Attribution

The input records, definitions and limitations are in the source repository. The complete release remains subject to author review.

## Interactive inspection of Table S18

With the label CSV regenerated by reproduce_paper.py, create the English evidence view. Place the offline audit folder beside this page. Use --home to direct the return link to an available file, for example the local audit report.

    python3 label_view.py ../displays/supplement/status_extension.csv ../displays/my-view.html --english --report status_extension/report.html --home status_extension/report.html

The view joins a MED-by-Crossref count table to prefix counts and the original report row numbers. It shows one role per endpoint and preserves all matching Crossref entries. The compact reviewer archive includes this view. The Chinese review page opens the same observations. Select **Reset** for all 595 pairs. Label and title comparisons are exploratory, with definitions and limitations in [the status guide](../docs/status.md).

## Interactive inspection of Table S19

    python3 prompt_view.py ../displays/supplement/prompt_pairs.csv ../displays/supplement/prompt_methods.csv ../displays/my-editorial.html --english

The tool matches six retrieval rules to the same 196 specified pairs. A separate group holds six unlisted candidates. No item identifies a recorded editorial decision. The references and counts in Fig. 3 and the companion workbook that come from the OSF study carry the following notice.

Ursić L, Vitlov N, Paloš AP, Marušić SL, Marušić A, Čudina K (2026).
How authors react to editorial prompts about corrections to cited literature: a cross-sectional study.
Open Science Framework, data files of 22 January 2026, https://osf.io/mw3uh/
Study article https://doi.org/10.1002/leap.2073

The adapted data are licensed under Creative Commons Attribution-ShareAlike 4.0 International, https://creativecommons.org/licenses/by-sa/4.0/. We retained cited-paper and notice DOI fields, normalized, excluded a non-DOI target and a self-link, reordered, de-duplicated, counted repeated pairs and compared the result with later index records. Original study decision fields were summarized in aggregate. No endorsement is implied.

This notice accompanies the OSF-derived information in origins.txt, reference.csv, frequencies.csv, different.csv, prompt_pairs.csv and prompt_methods.csv, and adaptations of that information in summaries and displays. The related lookup records retain their respective providers' terms. Neither the original manuscripts nor their authors' responses are reproduced. The code licence does not replace these terms. See docs/editorial-prompts.md and docs/data.md.

## Linked inspection of Table S20

The mentions command writes the coverage view, original identifier list, eligible uses and worksheet. The Mentions sheet in the workbook summarizes the eight outlets. See docs/coded-mentions.md in the source repository for exact commands, cautions on sampling and both PubMed XML comparisons.

Fleerackers A, Nehring L, Alperin JP, Enkhbayar A, Maggio LA, Moorhead L (2022).
Replication data for Identifying science in the news. Harvard Dataverse, V2.1.
https://doi.org/10.7910/DVN/WNDOFL
Original study https://doi.org/10.1007/s11192-022-04510-7

The manual coding file 6050037 is supplied under CC0 1.0,
https://creativecommons.org/publicdomain/zero/1.0/. We projected seven
fields from the original comma-separated file and checked them against the
tab-delimited export. Identifiers F000 to F673 preserve gold_id. We kept
URL, identifier, ResearchMentioned, HasLink, outlet and the calendar part
of mention_date. No story text, coder notes or Altmetric file is included.

Counts, DOI lookups and PubMed XML checks
are new analyses. The earlier researchers did not use NoticeTrace. A code
for a link to a press release can be positive. A link to a different news
story alone is negative. Consult codebook file 6050038. An additional local comparison used MentionExcerpt from both formats. The retained projection contains passage IDs, lengths and frequencies by title term. No news text is redistributed. No rights in the
source stories or external bibliographic records follow from the data waiver.

## Citation positions in Table S26 and Figure 6D

The 44 PLOS Biology Primers published in 2025 are used under CC BY 4.0. Per-article authors, rights statements, source DOIs, licence and transformations appear in examples/primers/NOTICE.txt in the accompanying repository. Keep that notice with derived displays and data. The stored comparison concerns explicit citation locations. It does not establish semantic attribution or the impact of a notice on that passage.
