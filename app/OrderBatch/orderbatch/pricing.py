"""Exact one-lookup sensitivity for V + x M using the Eisner–Severance method.

This module uses only the standard library and OrderBatch. A repeated matching
group is free at every eligible occurrence. Prices have units of volume/call.
Use Fraction or integer values. A choice at one exact price can differ from
both neighboring choices even though they all share the same optimum cost.
"""

from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass
from fractions import Fraction
from itertools import accumulate, pairwise

from .bands import _bands, banded
from .core import _nat, _reach, plan, prepare


@dataclass(frozen=True, slots=True)
class Choice:
    volume: int
    calls: int
    ends: tuple[int, ...]

    def cost(self, price):
        return self.volume + self.calls * price


@dataclass(frozen=True, slots=True)
class PriceMap:
    """at[i] applies at nodes[i]. after[i] applies until the next breakpoint."""

    nodes: tuple[Fraction, ...]
    at: tuple[Choice, ...]
    after: tuple[Choice, ...]
    solves: int

    def lookup(self, price):
        if type(price) not in (int, Fraction) or price < 0:
            raise ValueError("Price must be a nonnegative integer or Fraction")
        i = bisect_right(self.nodes, price) - 1
        return self.at[i] if self.nodes[i] == price else self.after[i]


def _trace(query, upper):
    """Trace optimal plans up to a price beyond the last change in call count."""
    if type(upper) is not int or upper <= 0:
        raise ValueError("Need a positive integer bound")
    saved = {}

    def value(x):
        if x not in saved:
            saved[x] = query(x)
        return saved[x]

    zero = Fraction(0)
    last = Fraction(upper)
    lo = value(zero)
    hi = value(last)
    pending_intervals = [(lo, hi)]
    knots = {zero}
    while pending_intervals:
        a, b = pending_intervals.pop()
        if a == b:
            continue
        if a.calls <= b.calls:
            raise ValueError("Inconsistent endpoint decisions")
        x = Fraction(b.volume - a.volume, a.calls - b.calls)
        if not zero <= x < last:
            raise ValueError("Invalid crossing or upper bound")
        c = value(x)
        if c.cost(x) == a.cost(x):
            knots.add(x)
        else:
            if c.cost(x) > a.cost(x) or not a.calls > c.calls > b.calls:
                raise ValueError("Inconsistent weighted solution")
            pending_intervals.extend(((a, c), (c, b)))
    nodes = tuple(sorted(knots))
    at = tuple(value(x) for x in nodes)
    after = tuple(value((x + y) / 2) for x, y in pairwise(nodes)) + (hi,)
    return PriceMap(nodes, at, after, len(saved))


def _inputs(reach, hits, weights, setup, bands):
    r = _reach(reach)
    w = tuple(_nat(x, "weight") for x in weights)
    if len(w) != len(r):
        raise ValueError("one weight is required per position")
    _nat(setup, "setup")
    steps = _bands(bands)
    # Validate each occurrence before deduplication, including boolean offsets.
    pairs = set()
    for hit in hits:
        if len(hit) != 2:
            raise ValueError("a free hit needs two endpoints")
        a, b = hit
        if type(a) is not int or type(b) is not int or not 0 <= a < b <= len(r) or b > r[a]:
            raise ValueError("hit is outside the feasible intervals")
        pairs.add((a, b))
    maximum = sum(w) + len(r) * (setup + max(v for _, v in steps))
    return r, tuple(sorted(pairs)), w, steps, maximum


def prices(reach, hits, weights, slack=2, setup=0, bands=((1, 0),), check=None):
    """Return a PriceMap. Reach and all eligibility constraints must be price independent.

    hits contains free (start, exclusive end) pairs. The band schedule encodes
    an optional ordered list of (first length, per-group surcharge) pairs.
    check, when given, is an callback called for each oracle query.
    """
    r, hits, w, steps, maximum = _inputs(reach, hits, weights, setup, bands)
    keys = tuple(k for k, _ in steps)
    lookup = set(hits)
    prefix = tuple(accumulate(w, initial=0))

    def solve(x):
        p, q = x.numerator, x.denominator
        a = q * setup + p
        scaled = tuple(f * q for f in w)
        fees = tuple((i, v * q) for i, v in steps)
        if steps == ((1, 0),):
            z = plan(prepare(r, hits, weights=scaled, setup=a), slack)
        else:
            z = banded(r, hits, weights=scaled, setup=a, bands=fees, slack=slack)
        i = vol = calls = 0
        for j in z.ends:
            if (i, j) not in lookup:
                vol += (
                    setup + prefix[j] - prefix[i] + steps[bisect_right(keys, j - i) - 1][1]
                )
                calls += 1
            i = j
        if z.cost != q * vol + p * calls:
            raise RuntimeError("Mismatched price")
        if check is not None:
            check(x, r, scaled, hits, a, slack, fees, z)
        return Choice(vol, calls, z.ends)

    return _trace(solve, maximum + 1)


def keep_counts(reach, hits, weights, slack=2, setup=0, bands=((1, 0),)):
    """Minimize fresh calls, then total groups, then fresh bytes, then longest first.

    Reuse must be free in the physical model. A base cost on every group, even
    a hit, encodes the group count. Python integers handle the exact scaling.
    This is an explicit policy change. It does not promise identical cuts.
    """
    r, hits, w, steps, maximum = _inputs(reach, hits, weights, setup, bands)
    beta = maximum + 1
    alpha = (len(r) + 1) * beta
    offers = tuple((a, b, beta) for a, b in hits)
    charge = setup + alpha + beta
    if steps == ((1, 0),):
        z = plan(prepare(r, offers, weights=w, setup=charge), slack)
    else:
        z = banded(r, offers, weights=w, setup=charge, bands=steps, slack=slack)
    calls, rest = divmod(z.cost, alpha)
    groups, volume = divmod(rest, beta)
    if groups != len(z.ends):
        raise RuntimeError("Group encoding failed")
    return Choice(volume, calls, z.ends)
