"""A separate exact solver for a staircase surcharge on batch length."""
from collections import deque
from .core import Plan, _nat, prepare


def banded(reach, offers=(), *, weights=None, setup=1, bands=((1, 0),), slack=2):
    """Minimize the full batch charge under a group-count budget.

    A fresh interval of k items pays setup + sum(weights) + f(k). Each (l,fee)
    pair sets f(k)=fee from length l through the next threshold minus one.
    Thresholds are increasing and start at 1. Fees need not be monotone.
    Offers are optional whole-group prices. The canonical tie order is unchanged.
    """
    s = _nat(slack, 'slack')
    r = tuple(reach)
    n = len(r)
    w = (0,) * n if weights is None else tuple(weights)
    d = prepare(r, setup=setup, weights=w).distance
    prefix = [0]
    for wx in w:
        prefix.append(prefix[-1] + wx)
    steps = []
    for low, fee in bands:
        _nat(low, 'threshold')
        _nat(fee, 'band fee')
        if (not steps and low != 1) or (steps and low <= steps[-1][0]):
            raise ValueError('thresholds must start at 1 and increase strictly')
        steps.append((low, fee))
    if not steps:
        raise ValueError('at least one band required')
    pieces = [(lo, hi-1, val) for (lo, val), (hi, _) in
              zip(steps, steps[1:]+[(n+1, 0)]) if lo <= n]
    reuse = [[] for _ in r]
    for offer in offers:
        if len(offer) not in (2, 3):
            raise ValueError('expected (start,end) or (start,end,price)')
        a, b = offer[:2]
        if not (type(a) is int and type(b) is int and 0 <= a < n and a < b <= r[a]):
            raise ValueError('offer is outside the feasible intervals')
        price = _nat(offer[2], 'price') if len(offer) == 3 else 0
        reuse[a].append((b, price))
    if not r:
        return Plan((), 0, 0, None, 0)
    runs = []
    end = n
    for i in range(n-1, -1, -1):
        if not i or d[i-1] != d[i]:
            runs.append((i, end))
            end = i
    previous = None
    table = []
    s = min(s, n-d[0])
    for t in range(s+1):
        current = [None] * n + [(0, 0)]
        nxt = [0] * n
        for left, end in runs:
            scores = [None] * (end-left)
            for lo, hi, fee in pieces:
                for penalty in range(1+int(t > 0)):
                    # Each moving window is in the next run (same budget)
                    # or the same run (previous budget).
                    vec = previous if penalty else current
                    start = left+lo if penalty else max(end, left+lo)
                    queue = deque()
                    for i in range(left, end):
                        lower = i+lo if penalty else max(end, i+lo)
                        upper = min(i+hi, end-1 if penalty else r[i])
                        while queue and -queue[0][2] < lower:
                            queue.popleft()
                        start = max(start, lower)
                        while start <= upper:
                            price, count = vec[start]
                            key = (price+prefix[start], count, -start)
                            while queue and key <= queue[-1]:
                                queue.pop()
                            queue.append(key)
                            start += 1
                        if queue:
                            price, count, cut = queue[0]
                            value = (setup+fee+price-prefix[i], 1+count, cut)
                            k = i-left
                            if scores[k] is None or value < scores[k]:
                                scores[k] = value
            for i in range(left, end):
                best = scores[i-left]
                for b, fee in reuse[i]:
                    if b < end and not t:
                        continue
                    price, count = (previous if b < end else current)[b]
                    best = min(best, (fee+price, count+1, -b))
                current[i] = best[:2]
                nxt[i] = -best[2]
        previous = current
        table.append(nxt)
    ends = []
    i = 0
    while i < n:
        j = table[s][i]
        ends.append(j)
        s -= 1 + d[j] - d[i]
        i = j
    return Plan(tuple(ends), previous[0][0], len(table), None, 0)
