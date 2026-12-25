# OrderBatch

Plan a list of records when the cache can return only whole groups. The
planner keeps records in order and limits the number of groups. The Python
library implements the planner and cache policies. A C++17 example applies
the same decision to an indexed gzip stream.

Suppose a service accepts two keys at a time. It already holds responses
for `AB` and `BC`. To fetch `ABC` it can request either `A` or `C`. Both
choices need one request and two groups. OrderBatch takes the longer first
group by default. Changing the tie can affect the next lookup.

## Try a lookup

Python 3.10 or newer is sufficient. Run from the repository root, or install
the package with `python3 -m pip install .` in a virtual environment.
The Python runtime uses only the standard library.

```python
from orderbatch import evaluate, limits, occurrences, plan, prepare, requirements

keys = ("A", "B", "C")
weights = (1, 9, 1)
reach = limits(weights, count=3, volume=11)
hits = occurrences(keys, reach, {("B",)})
problem = prepare(reach, hits, weights=weights, setup=0)

assert requirements(problem) == ((1, 2, 2),)
assert plan(problem, slack=1).cost == 11
best = plan(problem, slack=2)
assert best.ends == (1, 2, 3)
assert evaluate(problem, best.ends) == best.cost == 2
```

The hit on `B` needs a separate group on each side. Under the default
tie rule, a single fresh group wins until all three groups fit.

| Extra slots | Selected groups | Fresh cost |
| --- | --- | ---: |
| 0 | `ABC` | 11 |
| 1 | `ABC` | 11 |
| 2 | `A`, cached `B`, `C` | 2 |

## Run the examples

```sh
python3 -m examples.first_steps
python3 -m examples.call_prices
python3 -m examples.history
```

The examples cover expiry, an isolated choice at a price breakpoint, and
two histories that repeatedly favor different policies. See the
[model and API](docs/model.md) for the limits of each comparison.

## Build and read an archive

Install a C++17 compiler and the zlib development headers. This example
compiles in a temporary directory, creates three files with line indexes,
checks full decoding and prints three lines from the second file.

```sh
python3 -m examples.build_and_read demo-output
python3 -m orderbatch.reader demo-output/1.gz 1 4
```

For your own files, compile the writer and specify versions in chronological
order. Give each run its own new output directory. The first input produces
`0.gz` and `0.csv`, the second produces `1.gz` and `1.csv`.

```sh
c++ -std=c++17 -O3 native/ordergz.cpp -o ordergz -lz
./ordergz --solver sparse volume 16384 4 2 sparse-out first.txt second.txt
./ordergz --solver range volume 16384 4 2 range-out first.txt second.txt
cmp sparse-out/1.gz range-out/1.gz
cmp sparse-out/1.csv range-out/1.csv
```

Use `--no-probe` with either solver to skip its unrestricted pass.
The [writer notes](docs/writer.md) describe all policies, the index and
the memory limits. The Python wheel contains the reader. The native
sources and examples ship with the source distribution.

## Check a checkout

```sh
python3 -m unittest discover -s tests -v
```

The full suite uses a C++17 compiler and zlib. It compares the implementations
with explicit enumeration, checks price intervals, and verifies generated
files and line ranges. Keep Python assertions enabled.

## Research context

This is the reusable part of *Sparse dynamic programming for ordered
batching with overlapping cache entries and variable costs*. Recorded
timings belong to version 0.1.0 and its accompanying study programs.
The [change log](CHANGELOG.md) lists the changes in version 0.1.1.
The included tests compare the Python and C++ planners on constructed
inputs. These automated checks do not constitute independent replication.

The manuscript and supporting information describe the study methods and
the development of the software. The study archive holds the workload
inventories, timings, comparison scripts and third-party notices separately
from the software distribution.

No license has been selected for this distribution. Third-party tools
and libraries remain subject to their own terms.
