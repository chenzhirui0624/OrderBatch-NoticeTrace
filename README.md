# OrderBatch / NoticeTrace — SPE R8 research package

This is the author's public submission and reproducibility snapshot for the
Software: Practice and Experience (SPE) R8 manuscript:

**Sparse dynamic programming for ordered batching with overlapping cache entries and variable costs**

The repository is public. It has no DOI or selected redistribution license.

## Contents

- `app/OrderBatch/` — OrderBatch 0.1.1 source, native code, examples, tests and documentation.
- `app/NoticeTrace/` — NoticeTrace 0.5.0 source, tests, examples and supporting material.
- `app/ui/`, `app/checks/`, `app/run.py` — local demo service and its checks.
- `study/SPE_R8_20261224/论文与附件/` — R8 main article, supporting information, tables and figures.
- `study/NoticeTrace-SPE-R5/` — OrderBatch 0.1.0 study code, inputs, measurements, solver audit and price experiments.
- `study/SPE_R6_20261223/复现实验/`, `study/SPE_R6_20261223/图件与算法/` — reproduction drivers, evidence index and figures.
- `study/SPE_R6_Figures/` — main and supporting figures in multiple formats.
- `offline/` — verified offline Python/Node runtime assets and dependency notes.
- `SHA256SUMS.txt` — checksums for this snapshot. `study/SPE_R8_20261224/R8_SHA256SUMS.txt` covers the R8 files.

## Local quick check

From this directory, on Apple silicon macOS:

```sh
bash start.sh doctor
bash start.sh check
bash start.sh test
bash start.sh serve --open
```

The first command uses the bundled runtime. To use an existing Python 3.12
environment instead: `OB_PYTHON=/path/to/python3.12 bash start.sh check`.

`check` verifies the four main tables, abstract values, overlap cases, path
analysis and the recorded sensitivity results against the R8 manuscript.
The reproduction commands and environment notes are in `offline/README.md`.

## Status and scope

- This snapshot contains current submission and reproducibility material, not superseded drafts or earlier SoftwareX versions.
- The full study archive and the compatibility source are publicly available in this repository.
- The reported timings come from OrderBatch 0.1.0 and its original experiment drivers. The 0.1.1 distribution exposes both solvers and the optional preliminary sweep for compatibility checks.
- Before formal submission, the author should re-check the final approval, declarations, signature and submission-system answers.
