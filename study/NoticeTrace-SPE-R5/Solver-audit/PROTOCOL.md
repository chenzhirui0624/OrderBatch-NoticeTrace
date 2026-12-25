# A replacement test in the file writer

Recorded at 2026-12-23 12:09 UTC, before implementing or timing the alternative
C++ solver. This follow-up was motivated by the first writer results. It uses
the same sources and parameters and cannot serve as an independent workload.

The earlier writer experiment changes the objective, the cache, the amount
compressed and sometimes the lookup code. To measure the cost of the algorithm
itself, construct a single C++ executable with one switch at the ob::solve
call. Keep the Volume objective and the entire writer fixed, with byte
identities checked for both gzip files and indexes after every run. Implement
the dense Range alternative from Sections 3.3 and 3.11 with a prefix minimum
for the next distance run and a rolling minimum in the same run. Use the same
effective slack cap and the same empty-set fast path. Give BOTH solvers the
option of an unrestricted pass or no pass. Check both dense variants against
the sparse variants on the existing generated suite before timing them.

Use all 70 file versions and W = 4, 16 KiB, level 6 and s = 2. Add s = 32 as a
sensitivity to the budget drawn from the previous probe study. No file series
or controls are to be removed. At both budgets check cuts and compressor input
against the all-successor implementation. Keep the previous writer unchanged.
Record calls, matches, fresh volume, thresholds, passes, group boundaries and
file identities. The independent checker and raw-file setup are outside timing.

After one complete warm-up per algorithm, measure twelve paired rounds for
each combination of series and budget. Use three independently relabelled,
shuffled Williams squares on the four alternatives, one process per history
and method, no instrumented jobs in parallel. Use seed 772919 plus the
historical series index times 100 plus slack. Each of the four methods should
occur three times in each position. Post-run checks and deletion are outside
the timer. Wall time includes process start and exit, file reads, indexing,
compression and output writes without forced durability. Record solver time
inside the binary, excluding hit discovery but including setup of every
structure private to the solver, cut recovery and destruction of its scratch
data. Check output and timing files separately. Retain all rounds and report
medians, the paired directions and the dispersion, including adverse changes.
Compare both time measurements within this protocol only. No inference across
related inputs or across devices. The central comparison is Range and the
sparse planner with the same probe at s = 2, regardless of their ranking.
