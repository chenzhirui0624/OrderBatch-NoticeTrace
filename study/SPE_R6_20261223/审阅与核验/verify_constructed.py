"""Supplemental program checks on artificial inputs, outside the study data.

From GitHub/OrderBatch, use
    PYTHONPATH=. python3 -B ../../审阅与核验/verify_constructed.py
"""

from random import Random

from orderbatch import Window, banded, evaluate, limits, occurrences, plan, prepare


def enumerate_paths(reach, offers, weights, setup, slack, bands=((1, 0),)):
    prices = {}
    for i, j, cost in offers:
        prices[i, j] = min(cost, prices.get((i, j), cost))

    def visit(i, cost, cuts):
        if i == len(reach):
            yield cost, len(cuts), tuple(-end for end in cuts), cuts
            return
        for j in range(i + 1, reach[i] + 1):
            fee = next(v for start, v in reversed(bands) if j - i >= start)
            fresh = setup + sum(weights[i:j]) + fee
            charge = min(fresh, prices.get((i, j), fresh))
            yield from visit(j, cost + charge, (*cuts, j))

    all_paths = list(visit(0, 0, ()))
    cap = min(path[1] for path in all_paths) + slack
    best = min(path for path in all_paths if path[1] <= cap)
    return best[0], best[3]


def check_weighted(rng, count):
    for case in range(count):
        size = rng.randrange(1, 11)
        reach, weights = [], []
        for i in range(size):
            lower = max(i + 1, reach[-1] if reach else 1)
            reach.append(rng.randrange(lower, size + 1))
            weights.append(rng.choice([0, 0, 1, 2, 6, 100, rng.randrange(90)]))
        setup = rng.choice((0, 1, 3, 10, 1000))
        slack = rng.randrange(12)
        offers = [
            (i, j, rng.randrange(7))
            for _ in range(rng.randrange(3))
            for i in range(size)
            for j in range(i + 1, reach[i] + 1)
            if rng.random() < 0.7
        ]
        rng.shuffle(offers)
        bands = [(1, rng.randrange(9))]
        bands.extend(
            (k, rng.randrange(12)) for k in range(2, size + 5) if rng.randrange(3) == 0
        )
        problem = prepare(reach, offers, setup=setup, weights=weights)
        args = reach, offers, weights, setup, slack
        expected = enumerate_paths(*args)
        for method in ("dense", "bounded", "sparse"):
            answer = plan(problem, slack, method=method)
            assert (answer.cost, answer.ends) == expected, (
                case,
                method,
                answer,
                expected,
            )
            assert evaluate(problem, answer.ends) == expected[0]
        expected = enumerate_paths(*args, bands)
        answer = banded(
            reach, offers, weights=weights, setup=setup, slack=slack, bands=bands
        )
        assert (answer.cost, answer.ends) == expected, (case, answer, expected)
    print("Weighted inputs checked against all feasible partitions", count)


def groups(keys, history):
    reach = limits([1] * len(keys), count=3)
    offers = occurrences(keys, reach, history)
    ends = plan(prepare(reach, offers), 2).ends
    starts = (0, *ends[:-1]) if ends else ()
    return tuple(keys[i:j] for i, j in zip(starts, ends, strict=True))


def check_expiry(rng, histories, lookups):
    modes = ("never", "same", "surviving", "all", "either")
    for case in range(histories):
        depth, lifetime = rng.randrange(1, 9), rng.randrange(1, 14)
        windows = [
            Window(groups, depth=depth, lifetime=lifetime, guard=k) for k in modes
        ]
        keys = tuple(range(10))
        now = 0
        for step in range(lookups):
            if rng.random() < 0.4:
                keys = tuple(rng.sample(range(20), rng.randrange(16)))
            if rng.random() < 0.15:
                keys += (1, 2, 3)
            now += rng.randrange(3)
            quotes = [w.quote(keys, now) for w in windows]
            assert len({(q.groups, q.hit, q.observed) for q in quotes}) == 1, (
                case,
                step,
            )
            if rng.random() < 0.9:
                for window, quote in zip(windows, quotes, strict=True):
                    window.commit(quote)
    print(
        "Queries compared with replanning under four repeat guards", histories * lookups
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Keep assertions enabled.")
    rnd = Random(6113)
    check_weighted(rnd, 5000)
    check_expiry(rnd, 120, 150)
