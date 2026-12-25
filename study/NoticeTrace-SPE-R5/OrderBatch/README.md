# OrderBatch 0.1.0 · research implementation

This package accompanies *Sparse dynamic programming for ordered batching with overlapping cache entries and variable costs*. It contains a generic Python planner, a C++17 indexed gzip writer, verification programs, recorded outcomes and an inventory of source versions. The bibliographic implementation is preserved in its original R4 archive. This extension runs alongside it. The Git helper and revision manager are study integrations. They have not been installed on a live service.

Start in the OrderBatch directory. No example needs a network connection. For results and exact input identities see results, inputs and provenance. Read protocol/DESIGN.md, protocol/TOOL.md and protocol/CHANGES.md in that order. They distinguish original choices, additional work and selected diagnostics. The notes are local, editable records.

## Inspect two examples

Use Python 3.10 or later for the planner. CPython 3.12 is the reference for the study.

    python3 -B examples/first_steps.py
    python3 -B examples/build_and_read.py demo-output

The first command shows how a valuable hit can require two extra groups and why reusing cuts never authorizes stale responses. The second compiles the writer in a temporary folder, processes three small inputs, checks full decoding and retrieves three lines. It needs a C++17 compiler, its standard library and zlib development headers. It creates a **new** demo-output folder and fails if it already exists.

## Plan one list

    from orderbatch import limits, occurrences, prepare, plan, requirements, evaluate

    keys = ("A", "B", "C")
    weights = (1, 9, 1)
    reach = limits(weights, count=3, volume=11)
    eligible = {("B",)}
    offers = occurrences(keys, reach, eligible)
    problem = prepare(reach, offers, setup=0, weights=weights)
    result = plan(problem, slack=2)
    assert (result.ends, result.cost) == ((1, 2, 3), 2)
    assert evaluate(problem, result.ends) == 2
    assert requirements(problem) == ((1, 2, 2),)

Offsets are zero based. Each end is exclusive. An empty sequence has no ends. The default setup of 1 and zero weights minimize the number of misses for free reuse. Setup and weights price work and may differ from the sizes passed to limits. To use other legal intervals, supply a nondecreasing integer reach with i < reach[i] ≤ n. Each endpoint from i+1 through reach[i] must be legal.

Offers are (start, end) for a free response or (start, end, price) for a reuse fee. The planner keeps the cheapest price at an interval and takes only positive savings. One decision sees an immutable cache. The caller owns representation identity, scope, freshness and content verification. A normalized token is safe only if it uniquely identifies interchangeable content within that scope. Discovering every occurrence can be expensive on very repetitive input.

* plan uses a sparse sweep by default. The method values bounded and dense provide two comparisons. The unrestricted probe is omitted at slack zero. A returned threshold of None means it was not measured. The Plan cost is for the supplied instance and objective only.
* requirements reports each beneficial interval and the least slack at which that interval can occur in some partition. Such intervals can still conflict. Filtering at one slack can change the unrestricted threshold. Never reuse the filtered problem at a larger slack without restoring its discarded intervals.
* banded(reach, offers, weights=weights, setup=1, bands=((1,0),(10,1)), slack=2) adds one cost unit from group length ten onwards. It uses a different dense recurrence. Reuse offers quote the entire replacement price. There is no generic guarantee for arbitrary nonlinear or context-dependent encoders.
* Window(solver, depth=4, lifetime=1800, guard="surviving") tracks a single immutable scope. The callback receives keys and an immutable set of eligible group keys and returns tuples of groups. It must implement the specified canonical objective with free reusable groups. Call quote(keys, now), validate and fetch the missing groups, and commit(quote) only after success. A hit retains its observation time. The replay shares one integer timestamp across all newly fetched groups per lookup. A real client with independently timed replies must retain those times and enforce actual freshness and authorization before reuse. Reset the window on external insertion, changes of price or representation, refresh or a new solver. Mutable keys and concurrent writers are unsupported. The clock must be nondecreasing.

## Build real archives

    c++ -std=c++17 -O3 native/ordergz.cpp -o ordergz -lz
    ./ordergz volume 16384 4 2 new-directory first.txt second.txt
    python3 -B native/read_member.py new-directory/1.gz 0 1
    gzip -dc new-directory/1.gz

Arguments are policy, byte limit, history, slack, fresh destination and one or more files in chronological order. The destination parent must exist. A command writes one .gz file and one .csv index per input, numbered from zero. The range reader takes a start line inclusive and a stop line exclusive. Use only paired, trusted files. The flags volume, count, local, landmark and fill operate under a group limit. The single comparator has one member, no cache and no member size constraint.

Each LF terminates a record. A final line without LF stays intact. An oversize line occupies a whole member by itself. An empty file emits a valid empty member. Outputs decode to identical input bytes. Compression settings are fixed at level 6. A different zlib build can change the encoded bytes. The cache lives for one command. It stores complete raw keys and compressed members and expires unused keys by step. It is suitable for comparing consecutive versions in a local job. It is not a transactional archiver. A failed command can leave a partial output directory. Inputs need to be stable regular files and are held in memory.

The file writer accepts at most 256 MiB per input and 4 million records on grouped paths. History ranges from 0 to 32 and slack from 0 to 256. It rejects more than 10 million candidate hits or a bounded table exceeding 16 million cells. These are implementation limits. The header native/ordered.hpp exposes the integer solver ob::solve with an independently checked reach vector and positive savings. The low-level fill helper presumes validated input.

## Reproduce the evidence offline

Keep the supplied sibling Native-fixtures directory and original R4 archive in place. Run from OrderBatch with assertions enabled.

    python3 -B verify.py
    python3 -B -m unittest discover -s tests -v
    python3 -B verify.py --full
    python3 -B verify.py --full --old-tables --strict-native

The quick check verifies recorded hashes, derived totals, medians and the compressed input inventory. The test suite includes malformed values, canonical tie repair, random absolute-slot oracles, cost bands, 5,000 cross-runtime problems, cache expiry, repeated keys, stale plans and file slices. Full mode checks the R4 records, executes the tests and rebuilds the 15 deterministic R5 result files with a fresh temporary directory. There is no remote data fetch. The optional old table check needs python-docx 1.2.0, pypdf 6.21.4 and Pillow 13.0.0. The original bibliographic checks and preserved timing files are separate from newly measured R5 outcomes.

The full check also needs Git with the buffered batch-command protocol, gzip, zic, Node.js, a C++17 compiler (clang++ or g++) and zlib. Supply --node /path/to/node if needed. Run on a trusted local machine with scratch space. The reference versions are in protocol/environment.json. Native compression and compiler results may differ across systems. Full mode reports those differences and requires cut and source identities where applicable. Strict native mode also requires exact compressed outputs and compiled timezone digests. The R4 appendix contains its own records and optional broader validation steps.

The 15 deterministic comparisons do not include the seven version-specific timing files. Timing can be repeated by running each of native.py, writer.py, probe.py and guard.py in study with its documented command-line options and --timed. Use an empty output directory. No original file will be overwritten by the study record writers. Run the jobs one at a time. For the two pilot records repeat.py and guard4.py the window code is preserved in study/pilot. Do not compose averages from separately timed protocols.

Plotting is optional. The supplied source uses matplotlib 3.10.6 with NumPy and Pillow. To create four figure sets in a new directory, run

    python3 -B study/figures.py my-figures

No check implies independent human review. The private materials have not been assigned a blanket licence or published. Upstream works keep their own notices. Consult provenance/SOURCES.md before using any public-source inputs outside this review.

