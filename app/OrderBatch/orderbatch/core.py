"""Ordered partitioning under a group limit with item costs and reusable intervals.

Every plan reads a fixed snapshot. A positive discount is reusable each time an
eligible interval occurs. The caller determines eligibility before planning.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass


def _nat(v, what):
    if type(v) is not int or v < 0:
        raise ValueError(f"{what} must be a nonnegative integer")
    return v


@dataclass(frozen=True, slots=True)
class Problem:
    """Use prepare() to validate inputs and convert offered prices to discounts."""

    reach: tuple[int, ...]
    edge: tuple[tuple[tuple[int, int], ...], ...]
    setup: int
    volume: int
    distance: tuple[int, ...]
    matches: int
    max_disjoint: int
    max_saving: int
    cap: int


@dataclass(frozen=True, slots=True)
class Plan:
    """Ends are exclusive. The last end is the input length for a nonempty list."""

    ends: tuple[int, ...]
    cost: int
    passes: int
    threshold: int | None
    repairs: int

    @property
    def groups(self):
        return len(self.ends)


def _reach(values):
    """Every start permits all exclusive ends through its nondecreasing limit."""
    r = tuple(values)
    for i, end in enumerate(r):
        if type(end) is not int or not i < end <= len(r) or (i and r[i - 1] > end):
            raise ValueError("reach must be nondecreasing with i < reach[i] <= n")
    return r


def _offers(reach, offers):
    for entry in offers:
        if len(entry) not in (2, 3):
            raise ValueError("expected (start, end) or (start, end, price)")
        a, b = entry[:2]
        if not (
            type(a) is int and type(b) is int and 0 <= a < b <= len(reach) and b <= reach[a]
        ):
            raise ValueError("offer is outside the feasible intervals")
        yield a, b, _nat(entry[2], "price") if len(entry) == 3 else 0


def _runs(distance):
    """Constant-distance intervals, ending with the one containing the first item."""
    end = len(distance) - 1
    for i in range(end - 1, -1, -1):
        if i == 0 or distance[i - 1] != distance[i]:
            yield i, end
            end = i


def limits(sizes, *, count=None, volume=None):
    """Furthest feasible ends under optional count and/or additive size caps."""
    sizes = tuple(sizes)
    n = len(sizes)
    if count is None:
        count = n or 1
    if not _nat(count, "count"):
        raise ValueError("positive count required")
    if volume is None:
        volume = sum(_nat(w, "size") for w in sizes)
    else:
        _nat(volume, "volume")
        if any(_nat(w, "size") > volume for w in sizes):
            raise ValueError("a singleton exceeds the volume limit")
    result = []
    j = used = 0
    for i, w in enumerate(sizes):
        while j < min(i + count, n) and used + sizes[j] <= volume:
            used += sizes[j]
            j += 1
        result.append(j)
        used -= w
    return tuple(result)


def occurrences(items, reach, cached):
    """Locate every exact occurrence, including overlapping or repeated groups.

    Use a least-frequent item in each cached group as the search anchor. Confirm
    candidates by tuple equality. Token equality must imply interchangeability for
    this scope and encoding. The solver bound excludes this search.
    """
    reach = _reach(reach)
    x = tuple(items)
    if len(x) != len(reach):
        raise ValueError("items and reach must have the same length")
    positions = defaultdict(list)
    for i, token in enumerate(x):
        positions[token].append(i)
    hits = []
    for pattern in dict.fromkeys(cached):
        if not isinstance(pattern, tuple) or not pattern:
            raise ValueError("cached groups are nonempty tuples")
        best = len(x) + 1
        for off, key in enumerate(pattern):
            loc = positions.get(key)
            if not loc:
                break
            if len(loc) < best:
                best = len(loc)
                anchor, offset = loc, off
        else:
            for pos in anchor:
                i = pos - offset
                j = i + len(pattern)
                if i >= 0 and j <= reach[i] and x[i:j] == pattern:
                    hits.append((i, j))
    return tuple(hits)


def prepare(reach, offers=(), *, setup=1, weights=None):
    """Create the ordered problem from a hereditary reach vector and offers.

    A fresh [i,j) costs setup + sum(weights[i:j]). Offers are (i,j) for
    free reuse, or (i,j,price). Duplicate offers use the least price.
    Nonbeneficial offers are optional and can be left out of the optimization.
    """
    r = _reach(reach)
    n = len(r)
    _nat(setup, "setup")
    w = (0,) * n if weights is None else tuple(weights)
    if len(w) != n:
        raise ValueError("one weight is required per position")
    prefix = [0]
    for weight in w:
        prefix.append(prefix[-1] + _nat(weight, "weight"))
    active = {}
    for a, b, price in _offers(r, offers):
        saving = setup + prefix[b] - prefix[a] - price
        if saving > 0:
            out = active.setdefault(a, {})
            out[b] = max(out.get(b, 0), saving)
    edges = [()] * n
    for a, dct in active.items():
        edges[a] = tuple(dct.items())
    # The largest compatible set and the most valuable set can differ.
    d = [0] * (n + 1)
    card = [0] * (n + 1)
    credit = [0] * (n + 1)
    for a in range(n - 1, -1, -1):
        d[a] = 1 + d[r[a]]
        card[a], credit[a] = card[a + 1], credit[a + 1]
        for b, reward in edges[a]:
            card[a] = max(card[a], 1 + card[b])
            credit[a] = max(credit[a], reward + credit[b])
    cap = min(n - d[0], 2 * card[0])
    if setup:
        cap = min(cap, max(0, (credit[0] - 1) // setup))
    return Problem(
        r,
        tuple(edges),
        setup,
        prefix[-1],
        tuple(d),
        sum(map(len, edges)),
        card[0],
        credit[0],
        cap,
    )


def evaluate(p, ends):
    """Return the total charge and reject a malformed sequence of cuts."""
    at = 0
    cost = p.volume
    for b in ends:
        if type(b) is not int or not at < b <= len(p.reach) or b > p.reach[at]:
            raise ValueError("invalid cut")
        cost += p.setup - next((v for j, v in p.edge[at] if j == b), 0)
        at = b
    if at != len(p.reach):
        raise ValueError("incomplete partition")
    return cost


def greedy(reach):
    """Return the furthest legal cuts, starting at zero."""
    return _fill(_reach(reach))


def _fill(r):
    u = 0
    result = []
    while u < len(r):
        u = r[u]
        result.append(u)
    return tuple(result)


def _labels(r):
    """First leaf in each reach-tree subtree, in increasing child order."""
    n = len(r)
    rank = [0] * (n + 1)
    for i, parent in enumerate(r):
        rank[i], rank[parent] = rank[parent], rank[parent] + (rank[i] or 1)
    rank[n] = 0
    for i in range(n - 1, -1, -1):
        rank[i] += rank[r[i]]
    return rank


def _events(p):
    r, d, edge = p.reach, p.distance, p.edge
    n = len(r)
    phi = _labels(r)
    # Count distinct occupied labels for an inclusive prefix query.
    ranks = [0] * (n + 1)
    for a, row in enumerate(edge):
        if row:
            ranks[phi[a]] = 1
    for i in range(1, n + 1):
        ranks[i] += ranks[i - 1]
    loc = [-1] * (n + 1)
    loc[0] = 0
    width = 1
    for row in edge:
        for b, _ in row:
            if loc[b] == -1:
                loc[b] = width
                width += 1
    events = []
    for a in range(n, -1, -1):
        if a < n and edge[a]:
            # A hit starting here is allowed immediately after one ending here.
            k = ranks[phi[a]]
            for b, saving in edge[a]:
                events.append((a, b, loc[b], 1 + d[b] - d[a], k, saving))
        if loc[a] >= 0:
            events.append((a, -1, loc[a], 0, ranks[phi[a]], 0))
    return phi, loc, width, ranks[-1], events


def _sparse(p, slack, probe=True, repair=True):
    r, d, edges, lam = p.reach, p.distance, p.edge, p.setup
    n = len(r)
    if not p.matches:
        return Plan(_fill(r), p.volume + lam * d[0], 0, 0, 0)
    s = min(slack, p.cap)
    phi, loc, width, levels, events = _events(p)
    stop = (0, 0, -n, -n)
    inf = (2 * lam + 1, 3 * n + 1, 0, 0)
    passes = 0
    paid = [inf] * width
    table = []

    def sweep(unbounded):
        nonlocal passes
        passes += 1
        tree = [inf] * (levels + 1)
        all_best = inf
        row = [None] * width
        for a, b, pos, extra, k, saving in events:
            if b >= 0:
                if extra and not unbounded:
                    if not table:
                        continue
                    val = table[-1][pos]
                else:
                    val = row[pos]
                candidate = (val[0] + lam * extra - saving, val[1] + extra, -a, -b)
                if candidate < all_best:
                    all_best = candidate
                while k <= levels:
                    if tree[k] <= candidate:
                        break
                    tree[k] = candidate
                    k += k & -k
            else:
                # Unbounded mode pays for a long gap in the current sweep.
                # Bounded mode uses the previous budget at the same query cut.
                charge = (all_best[0] + lam, all_best[1] + 1, *all_best[2:])
                best = min(stop, charge if unbounded else paid[pos])
                if not unbounded:
                    paid[pos] = charge
                while k:
                    best = min(best, tree[k])
                    k &= k - 1
                row[pos] = best
        return row

    threshold = None
    unbounded = False
    if probe and slack > 0:
        row = sweep(True)
        threshold = row[0][1]
        if threshold > p.cap:
            raise AssertionError("unbounded optimum exceeds constructive cap")
        if slack >= threshold:
            table = [row]
            unbounded = True
        del row
    if not unbounded:
        for _ in range(s + 1):
            table.append(sweep(False))

    # Full greedy edges have zero excess. A crossing mark can win only
    # at the last greedy cut before the chosen rightmost next start.
    pos = fixes = 0
    result = []
    remaining = 0 if unbounded else s
    initial = table[remaining][0]
    while pos < n:
        record = table[remaining][loc[pos]]
        a, b = -record[2], -record[3]
        u = pos
        while u < a and r[u] <= a:
            u = r[u]
            result.append(u)
        if a == n:
            break
        if repair and u < a:
            far = a
            for v, saving in edges[u]:
                extra = 1 + d[v] - d[u]
                if v <= far or (not unbounded and extra > remaining):
                    continue
                tail = table[0 if unbounded else remaining - extra][loc[v]]
                if (tail[0] + lam * extra - saving, tail[1] + extra) == record[:2]:
                    far = v
            if far > a:
                a, b = u, far
                fixes += 1
        if u < a:
            result.append(a)
        result.append(b)
        if not unbounded:
            remaining -= int(phi[pos] < phi[a]) + 1 + d[b] - d[a]
        pos = b
    answer = Plan(
        tuple(result), p.volume + lam * d[0] + initial[0], passes, threshold, fixes
    )
    if answer.groups != d[0] + initial[1] or answer.groups > d[0] + slack:
        raise AssertionError("bad group count")
    return answer


def _dense(p, slack):
    """Use independent dense layers without the sparse budget bound."""
    n, d, r = len(p.reach), p.distance, p.reach
    if not p.matches:
        return Plan(_fill(r), p.volume + p.setup * d[0], 0, None, 0)
    s = min(slack, n - d[0])
    runs = tuple(_runs(d))
    pred = []
    suffix = [None] * n
    previous = None
    for t in range(s + 1):
        cur = [None] * n + [(0, 0, -n)]
        step = [0] * n
        for left, right in runs:
            if t:
                v = None
                for i in range(right - 1, left - 1, -1):
                    suffix[i] = v
                    if v is None or previous[i] < v:
                        v = previous[i]
            j = right
            best = cur[right]
            for a in range(left, right):
                while j < r[a]:
                    j += 1
                    best = min(best, cur[j])
                cand = best if not t or suffix[a] is None else min(best, suffix[a])
                score = (cand[0] + p.setup, cand[1] + 1, cand[2])
                for b, bonus in p.edge[a]:
                    if b < right and not t:
                        continue
                    alt = (previous if b < right else cur)[b]
                    score = min(score, (alt[0] + p.setup - bonus, alt[1] + 1, -b))
                cur[a] = (score[0], score[1], -a)
                step[a] = -score[2]
        pred.append(step)
        previous = cur
    at = 0
    out = []
    while at < n:
        b = pred[s][at]
        out.append(b)
        s -= 1 + d[b] - d[at]
        at = b
    return Plan(tuple(out), previous[0][0] + p.volume, len(pred), None, 0)


def plan(problem: Problem, slack: int = 2, *, method: str = "sparse") -> Plan:
    """Minimize cost, then group count, then prefer the longest first difference.

    slack is the allowed excess over the minimum feasible group count. sparse
    tries one unconstrained sweep first for positive slack, bounded skips that
    probe, dense is a separate range implementation.
    """
    _nat(slack, "slack")
    if method == "dense":
        return _dense(problem, slack)
    if method in ("sparse", "bounded"):
        return _sparse(problem, slack, probe=method == "sparse")
    raise ValueError("unknown method")
