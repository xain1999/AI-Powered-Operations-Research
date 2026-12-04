"""Chapter 22: allocating a shortage among dealers. Most margin, the
cost of a minimum fill rate, and three readings of "fair"."""
from __future__ import annotations

import pyomo.environ as pyo

from .. import diagnose as dg


def solve(C: dict, min_fill: float = 0.0) -> tuple[float, dict]:
    """Most margin [USD] such that every dealer receives at least
    min_fill of its order."""
    m = pyo.ConcreteModel()
    J = C["dealers"]
    m.y = pyo.Var(J, bounds=lambda m, j: (min_fill * C["order"][j],
                                          C["order"][j]))   # [unit]
    m.margin = pyo.Objective(expr=sum(C["margin"][j] * m.y[j]
                                      for j in J), sense=pyo.maximize)
    m.supply = pyo.Constraint(expr=sum(m.y[j] for j in J)
                              <= C["supply"])
    rep = dg.solve(m)
    if rep.objective is None:
        raise RuntimeError(rep.status)
    return rep.objective, {j: pyo.value(m.y[j]) for j in J}


def equal_fill(C: dict) -> dict:
    """Max-min fill rate: every dealer gets the same share of its
    order."""
    f = C["supply"] / sum(C["order"].values())
    return {j: f * C["order"][j] for j in C["dealers"]}


def equal_units(C: dict) -> dict:
    """Proportional fairness in units (max sum of log y): the same
    number of units for everyone, capped at the order. Water-filling."""
    left = float(C["supply"])
    open_ = sorted(C["dealers"], key=lambda j: C["order"][j])
    y = {}
    while open_:
        share = left / len(open_)
        j = open_[0]
        if C["order"][j] <= share:
            y[j] = float(C["order"][j])
            left -= y[j]
            open_.pop(0)
        else:
            for j in open_:
                y[j] = share
            break
    return y


def by_history(C: dict) -> dict:
    """Pro rata to last year's purchases, capped at the order (the
    rule the assistant proposed); leftover passed on pro rata."""
    y = {j: 0.0 for j in C["dealers"]}
    left = float(C["supply"])
    while left > 1e-9:
        open_ = [j for j in C["dealers"] if y[j] < C["order"][j] - 1e-9]
        if not open_:
            break
        w = sum(C["past"][j] for j in open_)
        give = {j: min(C["order"][j] - y[j], left * C["past"][j] / w)
                for j in open_}
        for j in open_:
            y[j] += give[j]
        left -= sum(give.values())
    return y


def measures(C: dict, y: dict) -> dict:
    fill = {j: y[j] / C["order"][j] for j in C["dealers"]}
    return {"margin": sum(C["margin"][j] * y[j] for j in y),
            "min_fill": min(fill.values()),
            "max_fill": max(fill.values()),
            "zero": sum(1 for v in y.values() if v < 1e-6)}


def whole_units(C: dict, y: dict) -> dict:
    """Round a continuous allocation to whole housings by largest
    remainders: floor every share, then give the units left over one
    at a time to the largest fractional parts. Each dealer moves by
    less than one unit, no order is exceeded and no more than the
    supply is shipped."""
    base = {j: int(y[j] + 1e-9) for j in C["dealers"]}
    left = int(min(C["supply"], round(sum(y.values()), 9))) \
        - sum(base.values())
    rest = sorted(C["dealers"], key=lambda j: base[j] - y[j])
    for j in rest[:max(left, 0)]:
        if base[j] < C["order"][j]:
            base[j] += 1
    return base
