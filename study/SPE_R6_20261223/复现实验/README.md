# Checking the article and its evidence

*Sparse dynamic programming for ordered batching with overlapping cache entries and variable costs*

The console output for these runs is in `../审阅与核验/核验日志`. Run the commands below from the directory containing this file. Use CPython 3.12 with assertions enabled. Keep the archive intact. Its SHA-256 is `fb730fbe1736221941a8ea865c679c6a238f290b291567eeb644ed0b17b24cc7`.

## Which version produced the measurements?

The experiments use OrderBatch 0.1.0, its study programs, the instrumented writer and the bibliographic replay. The release candidate in `../GitHub/OrderBatch` is 0.1.1. The latter includes the two solvers in one writer. The two versions have separate tests. No measurements in the article were replaced by times from the new package.

`R6_evidence_index.csv` maps 16 figures and 49 tables to the results and programs. Unless stated otherwise, paths start inside `NoticeTrace-SPE-R5` after extraction. Earlier file numbers in program documentation refer to that edition. For bibliographic material, the entry in the base-folder column identifies an inner ZIP and the folder inside it. The final column refers to files next to this README. Cells containing several paths use ` | ` as the separator. Table positions in the spreadsheet are the title rows starting in column B.

## Check the manuscript in place

The following commands need only the Python standard library. They read the ZIP in place.

```sh
python3 -B verify_article.py
python3 -B verify_paths.py
python3 -B sensitivity.py NoticeTrace-SPE-R5-offline.zip fresh-check
cmp fresh-check/round_sensitivity.csv diagnostics/round_sensitivity.csv
cmp fresh-check/path_sensitivity.csv diagnostics/path_sensitivity.csv
```

`verify_article.py` reads the four data matrices and the results paragraph of the abstract directly from the Word document. Use `--article FILE` for another copy that retains the same layout and numeric order. It rebuilds the counts, joins 55,110 Python timings to their cut digests, aggregates the paired writer measurements and checks output and index digests at both budgets. It compares the primary release histories and the bibliographic totals. Table 1 records zero disagreement because the enumeration programs abort on any error. Only the full run repeats those tests. This quick check cannot verify the prose or prove the algorithm.

`verify_paths.py` joins the priced and original inputs. It checks the overlap strata and each leave-one-path-out comparison. `sensitivity.py` creates Tables S44 and S45 in a new directory, here named `fresh-check`. The reductions in S44 use the recorded paired rounds. A negative reduction indicates a slower sparse build. In S45 a positive call or byte change means that breaking ties on bytes used more of the resource than Count. Shared inputs make the paths dependent.

## Reproduce the archived outcomes

The historical study is self-contained once its software prerequisites are installed. The shell examples assume a new working directory named `archive-check`. The original README gives the complete dependency list. The full reference run uses Git with batch-command support, C++17, zlib development files, gzip, zic, Node.js, python-docx 1.2.0, pypdf 6.21.4 and Pillow 13.0.0.

```sh
python3 -m zipfile -e NoticeTrace-SPE-R5-offline.zip archive-check
(
  cd archive-check/NoticeTrace-SPE-R5 || exit 1
  python3 -B verify_all.py --full --strict-native --old-tables --node node
)
```

The complete check verifies the original inventory and regenerates 19 deterministic files. It summarizes archived times. It does not measure a new speedup. Strict output equality can depend on the versions of zlib, gzip and the time-zone compiler. Use the internal README and `OrderBatch/protocol/environment.json` when comparing environments. To collect fresh timings, use the separate measurement command in that README with a new folder.

## Recreate Figure 5

With matplotlib 3.10.6 available, use the extracted records from the preceding step.

```sh
python3 -B figure5.py archive-check/NoticeTrace-SPE-R5/Prices/results/ties.csv fresh-plot
cmp fresh-plot/paths.csv diagnostics/paths.csv
```

The 18 rows are combinations of service, input history and cache depth. The underlying records include 1,002 bibliographic decisions. The remaining 219 records concern native releases and are excluded from this figure. Image metadata and rendering can differ across systems. Compare the values in `paths.csv`.

## Check the source candidate against the study

```sh
python3 -B compare_release.py --writer-only
python3 -B compare_release.py --node node
```

The second run includes the first. The program checks the offline archive digest, extracts it privately and replaces only implementation files in the temporary copy. Supply `--repo PATH` if the candidate source has moved. The writer comparison covers 70 versions at two budgets and four solver configurations. It checks 560 file/index pairs, complete streams, all indexed members and 1,680 range reads. The full comparison also checks the price outputs and the 15 deterministic library study files. Use the archived run above for the full original validation.

## Scope of the material

The record set contains selected response fields, release inputs, notices, raw timing rows and deterministic outputs. Full provider replies and full revision texts are absent. The original service state cannot be recreated from these files. A successful replay establishes internal consistency on the retained inputs. It does not establish independent human review, production performance or public redistribution rights. Keep this local review bundle separate from the source distribution. See the original notices and `OrderBatch/provenance` in the extracted archive before considering redistribution.
