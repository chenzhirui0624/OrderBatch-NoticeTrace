# Planning one ordered list

A list has `n` positions. An interval `[i, j)` starts at `i` and ends just
before `j`. Each nonempty group uses one slot. A manifest is a complete
partition. Offsets are zero-based. The last end is `n` unless the input is
empty.

## Feasibility and cost

- `limits(sizes, count=None, volume=None)` returns the last feasible exclusive
  end at each start, for additive sizes and an optional count limit.
  Each singleton must fit.
- A custom reach vector must be nondecreasing, with `i < reach[i] <= n`.
  Every intervening end must be legal. Deleting either end preserves feasibility.
- `occurrences(items, reach, cached)` locates each eligible tuple, including
  repeated and overlapping occurrences. Tokens must be hashable. Equality
  must imply interchangeable content for the caller. Frequent repetitions
  can make matching expensive.
- `prepare(reach, offers, setup=1, weights=None)` fixes a snapshot.
  A fresh interval costs `setup + sum(weights[i:j])`. Weights default to
  zero. Sizes for feasibility and weights for pricing may differ.
  Each offer is a pair `(i, j)` for free reuse or a triple `(i, j, price)`.
  Only the lowest price strictly below the fresh cost matters at an interval.

An offer may be used at every eligible position. The caller checks scope,
representation and freshness before planning. A response fetched for one
group first becomes available after this lookup.

## Solutions

`plan(problem, slack=2, method="sparse")` permits up to `slack` entries above
the minimum feasible group count. It minimizes total cost, then the number
of groups, then chooses the longer group at the first differing boundary.
Costs, limits and slack use nonnegative integers. A count limit must be positive.

| Method | States | Preliminary sweep |
| --- | --- | --- |
| `sparse` | Source and distinct match ends | When slack is positive |
| `bounded` | Source and distinct match ends | Off |
| `dense` | All positions | Off in the Python implementation |

A `Plan` has `ends`, `groups`, `cost`, `passes`, `threshold` and `repairs`.
A threshold of `None` means the unrestricted threshold was not computed.
Repairs count successful changes at crossing checks. The plan does not
predict a later cache. Use `evaluate(problem, ends)` to check coverage,
feasibility and cost. To check an external budget, also compare the number
of ends with `problem.distance[0] + slack`.

`requirements(problem)` reports each discounted interval and its minimum
slack. Intervals that pass individually can still conflict. The value concerns
feasibility, so an affordable match need not be used.

## Other prices

`banded` adds a length-dependent surcharge to each fresh group.
For example, `bands=((1, 0), (10, 1))` adds one unit at ten items. Thresholds
increase from one. Fees can fall. This uses a separate dense recurrence and
does not assume a constant split cost. An offer quotes the whole reuse price.

For free reuse, `prices(reach, hits, weights)` varies a per-call charge in
addition to fresh volume. Query the result with `lookup(x)`, using an
integer or `fractions.Fraction`. At a breakpoint the exact choice can differ
from either neighboring choice. `keep_counts` orders plans by fresh calls,
total groups, fresh volume and finally the first differing cut. It changes
the policy. Replay both policies from an empty cache before comparing
cumulative costs.

## A sequence of lookups

`Window(solver, depth=4, lifetime=None, guard="surviving")` stores group
identities and observation times. The callback accepts the current key
tuple and a frozen set of eligible tuples. It returns a complete ordered
partition as tuples of keys. Reuse must be free, fresh groups must have
positive cost and the caller must keep the objective and constraints fixed.

1. Call `quote(keys, now)` with a nondecreasing integer time.
2. Retrieve and validate the groups in `quote.missing`. Discard a failed lookup.
3. Call `commit(quote)` after success. A later commit invalidates outstanding
   quotes from that window. A hit retains its original observation time.

The lifetime includes its final time unit. The simulation timestamps all
misses at lookup time. A client with separately timed responses must track
actual observation times. A saved partition may still contain misses.
When a list has duplicate keys the surviving-hit shortcut is disabled.
The table gives the condition for reusing cuts when the keys are unchanged.

| Guard | Condition | Duplicate keys allowed |
| --- | --- | --- |
| `surviving` | Every hit in the last committed lookup remains eligible | No |
| `all` | Every group in the last partition is now eligible | No |
| `same` | The eligible set is unchanged | Yes |
| `either` | The `same` or `all` condition holds | Only via `same` |
| `never` | Always replan | — |

Reset the window after a profile change, external cache mutation or refresh.
Use a single writer per window.
