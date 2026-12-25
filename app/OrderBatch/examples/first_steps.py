#!/usr/bin/env python3
"""Compare a slot limit, a length surcharge and cache expiry on short lists."""

from itertools import pairwise

from orderbatch import Window, banded, limits, occurrences, plan, prepare, requirements


def divide(x, stops):
    return tuple(x[i:j] for i, j in pairwise((0,) + stops))


def count(keys, old):
    r = limits([1] * len(keys), count=2)
    p = prepare(r, occurrences(keys, r, old))
    return divide(keys, plan(p, 2).ends)


def main():
    p = prepare((3, 3, 3), [(1, 2)], weights=(1, 9, 1), setup=0)
    assert requirements(p) == ((1, 2, 2),)
    print("A fresh list has weights 1, 9, 1. Only the middle item is free.")
    print("That interval can enter a feasible solution at slack", requirements(p)[0][2])
    for s in (0, 1, 2):
        a = plan(p, s)
        assert a.cost == (2 if s == 2 else 11)
        print("slack", s, "cost", a.cost, "ends", a.ends)
    # A 3+1 split incurs the surcharge. A 2+2 split avoids it.
    t = banded([3, 4, 4, 4], setup=1, bands=((1, 0), (3, 1)), slack=0)
    assert t.ends == (2, 4) and t.cost == 2
    print("Stepped price with a surcharge from length 3. Ends", t.ends)
    # A hit retains its original timestamp, even when the partition repeats.
    history = Window(count, depth=2, lifetime=30)
    for when, v in ((0, "AB"), (1, "BC"), (2, "ABC"), (3, "ABC"), (34, "ABC"), (65, "ABC")):
        q = history.quote(v, when)
        print(
            "t",
            when,
            "groups",
            " | ".join(map("".join, q.groups)),
            "earlier cuts",
            q.reused_cuts,
            "requests",
            len(q.missing),
        )
        history.commit(q)  # all modeled fetches succeeded
    assert q.reused_cuts and q.missing == q.groups


if __name__ == "__main__":
    main()
