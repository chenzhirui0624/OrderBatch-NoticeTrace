"""Exact batch planning with ordered groups and a fixed cache."""

from .bands import banded
from .core import Plan, Problem, evaluate, greedy, limits, occurrences, plan, prepare
from .diagnostics import requirements
from .pricing import Choice, PriceMap, keep_counts, prices
from .window import Quote, Window

__version__ = "0.1.1"

__all__ = [
    "Choice",
    "Plan",
    "PriceMap",
    "Problem",
    "Quote",
    "Window",
    "banded",
    "evaluate",
    "greedy",
    "keep_counts",
    "limits",
    "occurrences",
    "plan",
    "prepare",
    "prices",
    "requirements",
]
