# Reproducing the R5 comparisons

Sparse dynamic programming for ordered batching with overlapping cache entries and variable costs

This local review package is self-contained for the recorded comparisons once the tools below are installed. Keep all files together. There is no account, server or network download in any command on this page. Neither the historic service responses nor their observation times can be recreated by these programs.

## Start here

Run from the directory containing this file using CPython 3.12, with assertions enabled.

    python3 -B verify_all.py
    python3 -B OrderBatch/examples/first_steps.py
    python3 -B Prices/examples.py
    python3 -B OrderBatch/examples/build_and_read.py example-output

The first three use the standard library and the supplied files. The fourth compiles the writer and needs an unused directory name, zlib and a C++17 toolchain. It writes sample gzip members, line indexes and recovered output.

## Rebuild the evidence

    python3 -B verify_all.py --full
    python3 -B verify_all.py --full --strict-native --old-tables

The second command is the complete reference check. It includes the first. Supply --node followed by an absolute path to Node.js if needed. The full run needs Git with the batch-command protocol, a C++17 compiler (clang++ or g++), zlib development files, gzip, zic and Node.js. The additional --old-tables check requires python-docx 1.2.0, pypdf 6.21.4 and Pillow 13.0.0. Reference tool versions are in OrderBatch/protocol/environment.json. Use a trusted local machine, a writable temporary directory and several minutes. A different gzip or timezone compiler may produce different bytes. The strict check treats those differences as failures even when cuts and decoded sources agree.

All three independent program invocations check the archived aggregates. Full mode additionally checks the R4 material, runs the test suite and compares 19 deterministic files. The first 15 are listed by OrderBatch/verify.py. The remaining four are Solver-audit/results/paired.csv and Prices/results/{states,choices,ties}.csv. Raw timing files are analyzed as recorded. The validator never requires wall times to agree across runs. An equality check does not establish independent replication, real traffic reduction, rights clearance or deployment.

## Guide to the modules

* **OrderBatch** contains the reusable library, a C++17 file writer, range reader and tests. Its README and study folder provide instructions. The deterministic direct solver visits every legal successor. The protocol directory distinguishes early choices and later diagnostics.
* **Native-fixtures** holds the selected offline inputs. The Git packs store objects. The study never builds or runs repository code. Consult OrderBatch/provenance/SOURCES.md, notices.csv and notices for original sources, identifiers, third-party terms and retained notices.
* **Solver-audit** isolates the planner change for Table 13, Table S31 and Figure S4. build.py reads the original writer, checks exact insertion points and instruments a temporary copy. It never changes OrderBatch. The single compiled writer selects a dense or sparse solver with the probe on or off. PROTOCOL.md defines the paired rounds. The tables results/rounds.csv and results/phases.csv use ns. For new measurements use an unused destination, first command below. The remaining two commands summarize a new run and redraw the archived figure, respectively. Plotting requires matplotlib 3.10.6 and its normal dependencies.

      python3 -B Solver-audit/replay.py --out new-measurements --timed
      python3 -B Solver-audit/verify.py --summarize new-measurements
      python3 -B Solver-audit/figure.py new-figures

* **Prices** provides an exact rational price map, a byte-based tie rule and separate checks for Table 14 and Tables S32–S33. Read PROTOCOL.md. The underlying parametric method is due to prior work, cited in the article. Run Prices/examples.py for the constructed breakpoint examples. The public entry points in price_map.py are prices and keep_counts. The latter encodes calls, groups and bytes in one exact integer charge. It deliberately changes the final tie order. The independent check minimizes the first two counts, reduces the physical slots and then solves a different two-criterion problem. The three CSV files join on item. In choices, at is the exact breakpoint and above is the immediately following open price interval. An interval can have no finite upper bound. No equivalent-byte charge is observed. Aggregating equal-state outcomes cannot predict choices under a changed history.
* **NoticeTrace-SPE-R4-replication-candidate.zip** is the complete unchanged input to the bibliographic replays. Its own README and R4_EVIDENCE.csv refer to the older numbering. R5 Tables 1–10 and S1–S18 retain those values. It contains selected projections of earlier replies, not full provider responses or full revision texts.

No verification step performs external publication or contacts service providers. Use the included material for local technical review. Original contributors retain their rights. The manuscript and supplement are outside this directory.

