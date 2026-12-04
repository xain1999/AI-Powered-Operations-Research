"""Solver-free checks for routes (Chapter 11)."""
from __future__ import annotations

from collections import Counter


def check(tour: list[int], n: int, depot: int = 0) -> list[str]:
    """A tour must start at the depot and visit each of the n nodes
    exactly once."""
    bad = []
    if not tour or tour[0] != depot:
        bad.append(f"tour does not start at depot {depot}")
    count = Counter(tour)
    bad += [f"node {v} visited {k} times" for v, k in count.items()
            if k > 1]
    missing = sorted(set(range(n)) - set(count))
    if missing:
        bad.append(f"{len(missing)} node(s) never visited: {missing}")
    bad += [f"unknown node {v}" for v in count if not 0 <= v < n]
    return bad
