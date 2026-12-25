# Indexed gzip writer

The writer processes regular files in the order given and caches exact
gzip members across versions. Compile with a C++17 compiler and zlib.

```text
ordergz [--solver sparse|range] [--no-probe] POLICY BYTE_LIMIT HISTORY SLACK NEW_DIRECTORY INPUT [INPUT ...]
```

| Argument | Meaning |
| --- | --- |
| `BYTE_LIMIT` | Maximum raw bytes per member, from 1 through 268435456 |
| `HISTORY` | Retained preceding manifests, 0 through 32 |
| `SLACK` | Extra entries above the minimum group count, 0 through 256 |
| `NEW_DIRECTORY` | A fresh path under an existing parent |
| `INPUT` | A stable regular file up to 256 MiB |

## Policies

- `count` minimizes new compression calls.
- `volume` minimizes source bytes passed to zlib.
- `local` takes the next affordable local reuse.
- `landmark` uses the content of a record near the right edge to pick a boundary.
- `fill` takes the longest feasible prefix.
- `single` emits one member per file, regardless of the limit, and disables reuse.

The first two policies accept `--solver` and `--no-probe`. Defaults are
`sparse` and the unrestricted pass when slack is positive. `range` selects
the dense solver. Compare the same policy, cap, depth, slack, input sequence
and zlib build when testing solver agreement.

## Record and index conventions

LF ends a record. A final unterminated record remains intact. An oversized
record occupies its own member. An empty input produces one empty gzip member.
Level 6 compression is fixed for the run. Outputs are `0.gz` and `0.csv`,
`1.gz` and `1.csv`, and so on.

Each index row contains exclusive, cumulative end offsets in lines, source
bytes and compressed bytes. The reader expects the generated index beside
its matching archive. It checks the header, offsets, byte counts and line
counts for decoded members. Supply trusted file pairs.

```sh
python3 -m orderbatch.reader versions/1.gz 3 8
```

This writes lines 3 through 7, with original line endings. The installed
`ordergz-read` command accepts the same arguments. Whole-stream decoding
also works with `gzip -dc versions/1.gz`.

## Resource use

The program keeps one input, the output, complete raw keys and cached gzip
members in memory. The grouped paths allow up to four million records and
ten million matching intervals. Bounded solvers reject a traceback table
above 16 million cells. A memory allocation can fail earlier.

The writer creates a new directory and reports progress as CSV on standard
output. It checks input metadata before starting. A failed write can leave
a partial directory. There is no transactional publication or guarantee
of power-loss durability. Phase timings end after the operating system
accepts the writes. Use a separate elapsed-time measurement for the whole job.

`ob::solve` and `ob::range` expect nondecreasing legal endpoints and
strictly positive savings for the supplied intervals. Their returned
`delta` is relative to fresh item volume plus the setup price times the
minimum group count. Callers of the low-level `ob::fill` helper must supply
a validated reach vector.
