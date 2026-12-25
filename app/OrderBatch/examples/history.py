"""Replay the four-key example using each policy's own cache."""

from itertools import pairwise

from orderbatch import Window, limits, occurrences, plan, prepare

SIZES = {"A": 1, "B": 1, "C": 2, "D": 3}


def schedule(depth, cycles, last):
    yield "AB"
    yield "BC"
    for _ in range(cycles):
        for i in range(depth):
            yield "ABC" if i % 2 == 0 else "ABCD"
        yield last


def replay(last, *, by_size, depth=2, cycles=4, slack=0):
    """Count fresh calls and units for either objective in Proposition 1."""
    if depth < 2 or cycles < 1 or last not in {"ABD", "BCD"}:
        raise ValueError("expected depth >= 2, cycles >= 1 and ABD or BCD")

    def solve(keys, cache):
        sizes = tuple(SIZES[k] for k in keys)
        reach = limits(sizes, count=2, volume=3)
        offers = occurrences(keys, reach, cache)
        if by_size:
            problem = prepare(reach, offers, setup=0, weights=sizes)
        else:
            problem = prepare(reach, offers)
        ends = plan(problem, slack).ends
        return tuple(keys[a:b] for a, b in pairwise((0,) + ends))

    history = Window(solve, depth=depth)
    calls = units = 0
    for t, row in enumerate(schedule(depth, cycles, last)):
        quote = history.quote(row, t)
        calls += len(quote.missing)
        units += sum(SIZES[key] for group in quote.missing for key in group)
        history.commit(quote)
    return calls, units


def main():
    print("Last list   Objective   Calls   Units")
    for last in ("ABD", "BCD"):
        for by_size in (False, True):
            calls, units = replay(last, by_size=by_size)
            name = "Volume" if by_size else "Count"
            print(f"{last:<12}{name:<12}{calls:>5}{units:>8}")


if __name__ == "__main__":
    main()
