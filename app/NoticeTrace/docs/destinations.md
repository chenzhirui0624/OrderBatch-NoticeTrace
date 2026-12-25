# Reading publisher destinations

## Compare fields before adjudicating

The operator supplies local, unqualified JATS-style XML. Only a correction document with a corrected-article relationship and a DOI in the link attribute produces a primary pair. A numeric identifier, title, genre label, embedded object ID or matching page button is separate evidence. Keeping these fields separate preserves an older definition when the supplementary check learns a new identifier scheme.

```sh
noticetrace jats examples/challenge/xml --targets examples/challenge/buttons.csv --snapshot examples/identifiers/follow.json --title-file examples/pathways/target_titles.csv --out diagnostic
noticetrace jats examples/repeated/xml --targets examples/repeated/buttons.csv --snapshot examples/pathways/follow.json --title-file examples/pathways/target_titles.csv --out repeated
```

Open target_checks.html and search for the DOI ending in 717059, then the one ending in 894462 in the second output. For each, compare the exact DOI in the XML link with its embedded DOI. Search the index from each candidate separately. A record returned from both services can repeat the same upstream association. Do not infer the intended target from a majority vote.

| Output | Unit and question |
| --- | --- |
| documents.csv | Was this file supported and which type did it declare? |
| publisher_pairs.csv | Which direct article–notice DOI pairs were found? |
| genre_checks.csv | Does the rule signal competing or incomplete labels? |
| target_checks.csv | How do the direct links compare with the observed web button set? Is an intermediate notice available locally? |
| relation_ids.csv | Within this specific relation do the link, embedded IDs and any mapped PMID coincide? |
| title_checks.csv | Does the normalized title match one of the possible targets? |

The optional targets file uses `notice_doi,article_doi,source_url`. Inspect the linked paper and verify page identity before transcribing a button. A button can lead to a previous notice. A one-hop check cannot rule out longer paths. Use one record per observation and follow the empty-field conventions in examples/repeated/buttons.csv. The title file uses `article_doi,title`. Selectors, title conventions and embedding practices vary. The supplemental embedded identifier check was inapplicable in all 93 PLOS and eLife projections. See [the specific comparison](identifier-plan.md) and [the separate follow-up](pathways-plan.md).

## Read the first PDF page offline

```sh
noticetrace pdf-links examples/pathways/geometry_74.json --out base
noticetrace pdf-links examples/pathways/geometry_74.json --profile frontiers --out constrained
noticetrace pdf-links examples/pathways/geometry_334.json --profile frontiers --continuations examples/pathways/lines_334.json --out wrapped
```

Each output supplies documents.csv, words.csv, summary.json and link_map.html. Test M040 in the first group and R006 in the second group. A printed identifier contributes a point at its word centre. The program counts distinct doi.org destinations covering that point. Self identifiers are excluded as printed test words. A non-self word can still link to the notice itself. No action, ambiguous actions and unprocessable pages are separate outcomes.

The unrestricted syntax accepts some fragments. The Frontiers profile requires a complete journal prefix, four-digit year and numeric suffix. The optional line check joins only a documented two-token pattern and examines both centres. [Timing of the profile decision](pdf-profile-note.md) and [the exploratory line procedure](line-breaks.md) are part of the analysis. Neither procedure covers arbitrary suffixes, image-only pages, other annotation types, document-wide links or reader behaviour.

## Prepare new trusted files

For fresh extraction only, install Poppler with `pdftotext` on PATH and pypdf in the Python environment. The recorded versions were 26.11.0 and 6.21.4, respectively. The core offline replay requires neither. The optional helpers are run from the source tree with NoticeTrace installed or `PYTHONPATH` set as in the README. Place a manifest in the same directory as locally available PDFs. Use plain filenames, one per row.

```csv
file,document_doi
notice.pdf,10.3389/fphar.2022.894462
```

```sh
python3 tools/project_pdf.py local/manifest.csv --out geometry.json
python3 tools/continuations.py local/manifest.csv geometry.json --out lines.json
noticetrace pdf-links geometry.json --profile frontiers --continuations lines.json --out checked-pdf
```

This converter assumes the first page is unrotated, has standard units and a zero-origin media box whose dimensions agree with Poppler. Unsupported cases are retained. The saved coordinates are in points measured from the upper left. The converter does not follow a link, execute scripts or infer that every glyph is correct. Check the printed text and page version yourself.

## Optional second reader

For the fixed 412 point checks, the script validation/reader_points.py verifies file digests before invoking the compiled macOS PDFKit helper. Repetition requires the original PDFs. The collection layout uses the DOI suffix as filename in the base directory or the retry directory recorded for each file. Generic PDF input uses the manifest route above.

```sh
swiftc validation/reader.swift -o local-reader
python3 validation/reader_points.py saved-pdfs local-reader --out reader.json
python3 validation/line_check.py
```

The first two commands make a new observation. Compare the new reader.json with examples/pathways/reader.json. The last command checks the stored observation independently of the new one. The 401 URL matches and 11 empty points concern coordinates selected by the first extractor. The second reader did not independently select words.

