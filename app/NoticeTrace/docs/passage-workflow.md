# From a news story to a reviewable passage

Start with a published story or an input that may be examined locally. A passage is the analyst’s reason to consult a paper. It could be a number, a map caption or a bibliographic detail. An article link alone cannot establish this relationship. NoticeTrace uses no language model and does not make editorial changes.

The paths below assume an installed console command in the root of a source tree. Replace `noticetrace` with `python3 -m noticetrace` after `export PYTHONPATH="$PWD/src"` to use the source directly. Create a new output path for each run.

## Build one project without writing CSV

```sh
noticetrace form --example examples/news/form.json --out entry.html
noticetrace inputs examples/news/form.json --out session
noticetrace trace examples/editorial/follow.json session/items.csv session/values.csv --events session/events.csv --out test-review
```

Open entry.html and load the example. It represents one paper used twice. The publication date belongs to the story. The edition date is the date attached to the version being read. The notice date and any distinct event date come from different fields. Leave missing optional information blank. The example illustrates republication that did not alter the selected percentages. The paper and event inputs come from [the editorial cases](editorial.md).

Save a project as JSON. For a new source, replace the sample in `inputs` with that file. This produces `items.csv`, `events.csv`, `values.csv` and `origins.txt`. Inspect these outputs before querying. Both passages and local notes may be sensitive. Only use public identifiers authorized for submission to the two indexing services.

```sh
noticetrace follow session/origins.txt --cache session-cache --out found.json
noticetrace trace found.json session/items.csv session/values.csv --events session/events.csv --out review
```

Only `follow` above contacts the internet. A fresh cache gives a new observation. Compare with the actual notice and the version of the article in use. One DOI can have several notices. A missing event, different quantity, incompatible unit or exact match to neither value calls for inspection. Use plain decimal strings without grouping, such as 34700. Enter a common quantity key and an identical unit only when the underlying concepts already correspond. There is no unit conversion, precision tolerance or automatic inference of what the writer meant.

Open trace.html. Select a use and a notice to check the supporting sources. Distinguish the time from first publication from the time since a named edition. A date conflict withholds a single interval. A source that intentionally quotes both numbers may justify a different decision from a sentence that gives only the first. Save and restore the JSON against the same batch. Export the decisions as CSV for analysis. Browser memory disappears when the page closes. Do not share a filled worksheet with the next reviewer.

The companion count refers to a prior or revised value with the opposite side present in the **same observation**. The article, outlet, URL, publication field, edition day, notice, quantity and unit must match. A missing URL or edition day leaves the comparison blank. Zero means an eligible comparison with no such companion. Version dates are only as precise as the supplied observations. The [retrieval guide](passage-retrieval.md) explains how to choose candidate passage IDs when an excerpt is still unknown.

## Dated copies

```sh
noticetrace history examples/archive/manifest.csv examples/archive/probes.csv --observed examples/archive/counts.csv --out observations
noticetrace trace examples/news/follow.json examples/news/items.csv examples/news/values.csv --events examples/news/events.csv --history examples/archive --out timeline
```

The first command reuses observations. For a fresh extraction use `--html saved-pages` instead of `--observed examples/archive/counts.csv`. The manifest gives a unique capture ID, UTC time, matching page URL, evidence URL, flat filename and SHA-256 digest. Save copies in UTF-8. Give `--history` the directory containing the three matching inputs named manifest.csv, probes.csv and counts.csv. Inspect the captured copy before assigning an interpretation. Absence of a number in this search is inconclusive about an equivalent phrase or an image. A change between two observations does not establish the date of the edit.

## Multiple news pages

```sh
noticetrace intake examples/digest/observations.json --out sources
noticetrace desk examples/digest/follow.json sources/items.csv --out unchecked
noticetrace desk examples/digest/follow.json sources/items.csv --events examples/phrases/events.csv --out checked
noticetrace phrases examples/digest/observations.json examples/digest/follow.json examples/phrases/probes.csv --observed examples/phrases/observed.json --out wording
```

In checked/desk.html inspect G036. Both indexes identify the notice. The online date precedes the digest and the MED day follows it. Check the basis before reporting a lag. The additional event file records the Crossref date and its field in the note. An incomplete month stays in the note without inventing day one.

For your own material, prepare UTF-8 copies of public pages you may use and a manifest with `page_id,file,outlet,published,item_url`. Use one unique page ID per story, an ISO calendar day and a plain filename. The adapter expects one article and optionally one descendant div with a specific class token. Supply `--identity` only when the page exposes the expected Open Graph URL and publication date.

```sh
noticetrace intake manifest.csv --html saved-pages --region post-content --identity --out batch
noticetrace follow batch/origins.txt --cache article-cache --out batch.json
noticetrace desk batch.json batch/items.csv --out pending
noticetrace phrases batch/observations.json batch.json probes.csv --html saved-pages --out text-checks
```

The collection is local except for `follow`. Check pages.csv for unusable pages. links.csv records positions among eligible resolver anchors. items.csv collapses repeats per page and paper. Each probe needs `probe_id,item_id,article_doi,notice_doi,before,after`. Require an exact paper–notice association. A new page layout may require a different extractor. The supplied selector is specific to the example.

The paired strings are analyst inputs. The matcher uses Unicode NFC, case folding, collapsed whitespace and literal spans with word boundaries. Positions refer to normalized paragraph text with zero-based starts and exclusive ends. Paragraph numbers are one-based in the selected region. A shorter occurrence wholly inside the alternative remains in spans.csv, but is not counted as a separate hit. G029 illustrates an earlier spelling in a reference. G061 illustrates a nested title. Even a co-located link does not prove substantive reliance. Negative searches cannot rule out paraphrase, translation, tables or pictures.
