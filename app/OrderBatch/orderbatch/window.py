"""Commit-aware reuse of a previous ordered partition within a single stable scope."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from .core import _nat


@dataclass(frozen=True, slots=True)
class Quote:
    keys: tuple
    groups: tuple
    hit: tuple
    observed: tuple
    lookup_time: int
    reused_cuts: bool
    _eligible: frozenset | None
    _token: object

    @property
    def missing(self):
        return tuple(g for g, ok in zip(self.groups, self.hit, strict=True) if not ok)


class Window:
    """Keep the last committed partitions and each group's observation time.

    solver(keys, eligible) returns an ordered partition of immutable keys.
    Reuse is free and each fresh group has positive cost. Start a new window
    if the scope, prices, limits, tie rule or external cache contents change.
    Use one integer time unit throughout. A group of age lifetime still qualifies.

    For a repeated request with distinct keys, "surviving" keeps the cuts if
    every previous hit is eligible. "all" requires every previous group.
    "same" compares the entire eligible set and also works with duplicate keys.
    "either" accepts "same" or "all". "never" always calls the solver.
    The caller stores the response bodies.
    """

    def __init__(self, solver, *, depth=4, lifetime=None, guard="surviving"):
        if not callable(solver):
            raise TypeError("pass a solver bound to an immutable scope")
        if not _nat(depth, "depth"):
            raise ValueError("retain at least one manifest")
        if lifetime is not None:
            _nat(lifetime, "lifetime")
        if guard not in ("surviving", "all", "same", "either", "never"):
            raise ValueError("invalid guard")
        self._solver = solver
        self._live = lifetime
        self._guard = guard
        self._history = deque(maxlen=depth)
        self._last = None
        self._token = object()

    def quote(self, keys, now):
        """Plan a lookup without changing the committed history."""
        _nat(now, "time")
        x = tuple(keys)
        last = self._last
        if last is not None and now < last.lookup_time:
            raise ValueError("lookup times must be nondecreasing")
        expiry = self._live
        eligible = {
            g: t
            for row in self._history
            for g, t in row
            if expiry is None or 0 <= now - t <= expiry
        }
        mode = self._guard
        snapshot = frozenset(eligible) if mode in ("same", "either") else None
        saved = False
        if mode != "never" and last is not None and x == last.keys:
            if mode in ("same", "either") and snapshot == last._eligible:
                saved = True
            elif mode != "same" and len(set(x)) == len(x):
                if mode in ("all", "either"):
                    saved = all(g in eligible for g in last.groups)
                else:
                    saved = all(
                        not ok or g in eligible
                        for g, ok in zip(last.groups, last.hit, strict=True)
                    )
        if saved:
            groups = last.groups
        else:
            groups = tuple(
                self._solver(x, snapshot if snapshot is not None else frozenset(eligible))
            )
            at = 0
            for g in groups:
                if type(g) is not tuple or not g or x[at : at + len(g)] != g:
                    raise ValueError("solver returned a malformed partition")
                at += len(g)
            if at != len(x):
                raise ValueError("incomplete result")
        hits = tuple(g in eligible for g in groups)
        times = tuple(eligible.get(g, now) for g in groups)
        return Quote(x, groups, hits, times, now, saved, snapshot, self._token)

    def commit(self, quote):
        """Call only after successful retrieval and validation of the complete reply.

        The replay records all misses at the snapshot time. A physical system with
        per-response times must retain those actual times and recheck validity.
        """
        if not isinstance(quote, Quote) or quote._token is not self._token:
            raise ValueError("stale or foreign quote")
        self._history.append(tuple(zip(quote.groups, quote.observed, strict=True)))
        self._last = quote
        self._token = object()
