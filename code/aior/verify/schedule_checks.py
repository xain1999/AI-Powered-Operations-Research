"""Solver-free checks for job-shop schedules (Chapter 9). They read
only the data and the start times, never the model."""
from __future__ import annotations

import math
from itertools import pairwise

from ..data.kestrelwood import ShopData


def check(S: ShopData, start: dict[tuple[int, int], float],
          makespan: float, tol: float = 1e-6,
          integer: bool = True) -> list[str]:
    """Model 9.1's domain first: finite starts in [0, H - p], integer
    unless integer=False; then precedences, overlaps, makespan."""
    bad: list[str] = []
    H = sum(d for job in S.jobs for _, d in job)    # horizon, from data
    for (j, k), s in start.items():
        d = S.jobs[j][k][1]
        if not math.isfinite(s):
            bad.append(f"job {j} op {k}: start is not finite")
        elif integer and abs(s - round(s)) > tol:
            bad.append(f"job {j} op {k}: start {s:g} is not an integer")
        elif not -tol <= s <= H - d + tol:
            bad.append(f"job {j} op {k}: start {s:g} outside the "
                       f"horizon [0, {H - d}]")
    if bad:
        return bad
    per_machine: dict[int, list[tuple[float, float, str]]] = {}
    last_end = 0.0
    for j, job in enumerate(S.jobs):
        prev_end = 0.0
        for k, (mach, d) in enumerate(job):
            if (j, k) not in start:
                bad.append(f"job {j} op {k}: no start time")
                continue
            s = start[j, k]
            if s < prev_end - tol:
                bad.append(f"job {j} op {k} starts at {s:g}, before "
                           f"op {k - 1} ends at {prev_end:g}")
            prev_end = s + d
            last_end = max(last_end, prev_end)
            per_machine.setdefault(mach, []).append(
                (s, s + d, f"job {j} op {k}"))
    for mach, ops in per_machine.items():
        ops.sort()
        # sorted by start: any overlap shows up in an adjacent pair
        for (_, e1, a), (s2, _, b) in pairwise(ops):
            if s2 < e1 - tol:
                bad.append(f"machine {mach}: {a} and {b} overlap")
    if abs(makespan - last_end) > tol:
        bad.append(f"reported makespan {makespan:g}, "
                   f"actual {last_end:g}")
    return bad


def lower_bound(S: ShopData) -> int:
    """No schedule can beat the longest job or the busiest machine."""
    job = max(sum(d for _, d in j) for j in S.jobs)
    load: dict[int, int] = {}
    for j in S.jobs:
        for mach, d in j:
            load[mach] = load.get(mach, 0) + d
    return max(job, max(load.values()))
