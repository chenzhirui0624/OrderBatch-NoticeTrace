"""Ordered batching over hereditary interval limits."""
from . import core
from .core import Plan, Problem, evaluate, limits, plan, prepare
from .bands import banded

__version__ = "0.1.0"
__all__ = ["Plan", "Problem", "evaluate", "greedy", "limits", "occurrences", "plan", "prepare", "banded"]


def _reach(iterable):
    r = tuple(iterable)
    for a, b in enumerate(r):
        if type(b) is not int or not a < b <= len(r) or (a and b < r[a-1]):
            raise ValueError('reach must be nondecreasing with i < reach[i] <= n')
    return r


def greedy(reach):
    """Longest legal steps on a validated reach array."""
    return core.greedy(_reach(reach))


def occurrences(items, reach, cached):
    """Find all feasible exact hits, including repeated and overlapping positions."""
    return core.occurrences(items, _reach(reach), cached)

from .window import Quote, Window
__all__ += ["Quote","Window"]

from .diagnostics import requirements
__all__.append("requirements")
