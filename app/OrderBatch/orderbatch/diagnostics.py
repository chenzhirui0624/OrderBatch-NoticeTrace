"""Explain why a positive credit can be unusable at a given budget."""

from .core import Problem


def requirements(problem: Problem):
    """Return (start, end, minimum extra groups) for each positive offer.

    The threshold is for including this particular group in at least one
    legal partition. Different groups meeting their thresholds need not be
    jointly usable, optimal or worth selecting. No matched price is altered.
    """
    reach = problem.reach
    suffix = problem.distance
    result = []
    at = prefix = 0
    for start, edges in enumerate(problem.edge):
        # First number of greedy groups reaching or passing start.
        if at < start:
            at = reach[at]
            prefix += 1
        for end, _ in edges:
            result.append((start, end, prefix + 1 + suffix[end] - suffix[0]))
    return tuple(result)
