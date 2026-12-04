"""Independent checks of vehicle routes (Chapter 19): every customer
served once, loads within capacity, time windows met with service
times, and the distance recomputed from coordinates."""
from __future__ import annotations

from ..models.vrp import Instance

TOL = 1e-6


def check(I: Instance, routes: list[list[int]]) -> list[str]:
    bad: list[str] = []
    seen = [c for r in routes for c in r]
    for c in range(1, I.n):
        k = seen.count(c)
        if k != 1:
            bad.append(f"customer {c} visited {k} times")
    if len(routes) > I.vehicles:
        bad.append(f"{len(routes)} routes > {I.vehicles} vehicles")
    for k, r in enumerate(routes, 1):
        load = sum(I.demand[c] for c in r)
        if load > I.capacity + TOL:
            bad.append(f"route {k}: load {load:g} > {I.capacity:g}")
        if I.ready is None or I.due is None:
            continue
        t, prev = I.ready[0], 0
        for c in [*r, 0]:
            t = max(t + I.minutes * I.dist(prev, c), I.ready[c])
            if t > I.due[c] + TOL:
                bad.append(f"route {k}: arrives at {c} at {t:.1f}, "
                           f"due {I.due[c]:g}")
            t += I.service if c != 0 else 0.0
            prev = c
    return bad


def length(I: Instance, routes: list[list[int]]) -> float:
    return sum(I.dist(a, b) for r in routes
               for a, b in zip([0, *r], [*r, 0], strict=True))
