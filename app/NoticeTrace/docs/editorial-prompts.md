# Can a lookup recover a notice that somebody was asked to review?

This comparison replays published editorial records against a later index snapshot. It appears in Figure 3A–C and supplementary Table S19. People involved in the originating study did not evaluate NoticeTrace. These records supply evidence of earlier editorial prompts, not timings, usability outcomes or an error rate in news.

## Source and units

[Ursić and colleagues](https://doi.org/10.1002/leap.2073) studied articles accepted by the *Journal of Global Health* in 2021–2023. Production used eXtyles and Edifix, which draw on Crossref and MEDLINE. Of 264 tagged items, the study excluded 34 version-related records before releasing the 230 observations used here. Prior selection on indexing makes the exercise conditional on recorded prompts. It cannot estimate sensitivity on an unselected population.

The authors' assessments and the original researchers' two decision columns agree on all 230 rows. There are 228 unchanged rows, one change to a reference and one change to text and findings. A non-DOI notice URL and a self-link were excluded from retrieval. Both were unchanged. The 228 eligible rows form 196 distinct ordered pairs for 186 cited papers. These two counts of 228 describe different things. The number of notices per article is one on 178 articles, two on six and three on two.

This was exploratory. The published totals and distribution of decisions were known before the article lookup. A local plan specified article-only inputs before the new lookup. No labels, response fields or known notice identifiers were passed to `follow`. Only cited identifiers were sent, and notice identifiers were followed if returned by the index. New queries can produce different records.

## Offline replay

Run in the repository root, using Python 3.9 or newer. Use a new output directory. The program writes no individual decisions. It verifies each route using a separate SQLite implementation, recalculates all six strategies, checks overlap with 16 earlier searches and verifies the two-ended follow-up on the 23 discrepancies.

    export PYTHONPATH="$PWD/src"
    python3 validation/prompt_check.py --out prompts-check
    python3 validation/reproduce_paper.py --out displays

The first command after setup makes `prompt_pairs.csv` and `prompt_methods.csv`. The latter command also gives a two-level interactive inspection in `displays/editorial.html`. Results are based on the transferred identifiers, the two saved lookups and the stored outputs of one comparator component. The default replay does not reconstruct decisions from individual rows.

To recheck the original rows, obtain the [unaltered TSV](https://osf.io/download/7wn43/) in `data_tab_delimited` from the [OSF project](https://osf.io/mw3uh/). Save outside the repository, without opening and re-saving in a spreadsheet editor. Point FILE to that path. For the optional direct comparison, set CHECKOUT to a trusted local [citecheck revision](https://github.com/hyeonjoong/citecheck/tree/f7f167e2a138a414a05254deff75e72b1981d89a). Either option can be used independently. The tested component is its update classifier, not end-to-end bibliography screening.

    python3 validation/prompt_check.py --source "$FILE"
    python3 validation/prompt_check.py --checkout "$CHECKOUT"

TSV SHA-256 `c84d117285963fb5ea63f2756ee6cf9043160b513e51d852c2360fde79c21c18`. This file is an Excel text export. The five selected fields contain ASCII. Our projection ignores other fields. A separate read of the [original workbook](https://osf.io/download/r8udp/) compared the `data` columns F, G, U, V and W in order. The workbook digest is `b968326d3b886866b3b081132939e690bb917422129ea779c7783a19cb2c7b7a`. The common five-field digest is `44c72c6dd50e8fb2a0ce1844ef87a260f12a26c14cb49cabd06ade8181fcc563` after omitting headers and empty rows, trimming strings, joining with tabs, appending LF to each record and encoding as UTF-8. The workbook and TSV are two formats of the same study.

## Reading the files

* `examples/prompts/origins.txt` contains only 186 normalized identifiers. `lookup.json` records the later search. The reference list has one row per pair, and `frequencies.csv` also gives its multiplicity. No manuscript identifiers or per-record decisions are supplied.
* `source_rows` counts appearances of that exact pair. Zero marks a candidate outside the published list. `single` and `reverse` use the same Crossref array in opposite order. `two` caps distinct candidates in received order. `crossref`, `med` and `union` retain all qualifying pairs on the indicated route. `appeared_earlier` is article-level overlap, not notice-level overlap.
* Of 196 pairs, 154 were recovered by both, 22 by Crossref alone and three by MED alone. The union recovered 179 (91.3%) and represented 207 of 228 eligible prompts. Removing four papers present in previous searches left 173 of 190 specified pairs. The single-target comparator covered 166. All six methods retrieved both prompts linked to changes. The additional matches do not show that a decision would have changed.
* The desk's MED warning signals a relation without a target PMID somewhere on a paper. It cannot assign an unlinked string to a missing notice. Of 14 papers without any candidate, 13 carried this warning. Fifteen of 17 missing pairs involved a flagged paper. Two missed pairs belonged to papers that did have another candidate.
* `different.csv`, `different.json` and `returned.csv` belong to a separate diagnostic pass that was given both endpoints. Only the 17 misses and six unlisted pairs entered this pass. `diag_*` fields are empty outside this subset. Six unlisted pairs were reciprocal in Crossref and four also in MED. Fourteen missed targets had no unique MED identifier. Two Crossref requests returned another identifier. One of those two has a MED expression-of-concern relation for the paper. These observations may overlap. They do not determine the present status of a publication. No result from the diagnostic pass was counted as article-only recovery.

## Attribution and scope of reuse

Ursić L, Vitlov N, Paloš AP, Marušić SL, Marušić A, Čudina K (2026).
How authors react to editorial prompts about corrections to cited literature: a cross-sectional study.
Open Science Framework, data files of 22 January 2026, https://osf.io/mw3uh/
Study article https://doi.org/10.1002/leap.2073

The adapted data are licensed under Creative Commons Attribution-ShareAlike 4.0 International, https://creativecommons.org/licenses/by-sa/4.0/. We retained cited-paper and notice DOI fields, normalized, excluded a non-DOI target and a self-link, reordered, de-duplicated, counted repeated pairs and compared the result with later index records. Original study decision fields were summarized in aggregate. No endorsement is implied.

This notice accompanies the OSF-derived information in origins.txt, reference.csv, frequencies.csv, different.csv, prompt_pairs.csv and prompt_methods.csv, and adaptations of that information in summaries and displays. The related lookup records retain their respective providers' terms. Neither the original manuscripts nor their authors' responses are reproduced. The code licence does not replace these terms. See docs/editorial-prompts.md and docs/data.md.

## Cross-checking the numeric links

A separate PubMed XML parse in `examples/prompts/editorial-xml.json` agrees with all 348 MED record DOIs and both directions of 161 numeric article–notice pairs. The XML projection also retained 27 references without a target PMID on 26 records. No DOI hints in these references enter the comparison. The two views share PubMed as their underlying source. Run `python3 validation/mentions_check.py` under the same environment for both the editorial and [coded news](coded-mentions.md) checks.
