"""Warehouse location with cost and emissions (Model 7.2). Pareto
points by the epsilon-constraint and weighted-sum methods."""
from __future__ import annotations

import pyomo.environ as pyo

from ..data.kestrelwood import FacilityData
from . import cfl


def _with_emissions(F: FacilityData, g, e) -> pyo.ConcreteModel:
    m = cfl.build(F, strong=True)
    m.cost = pyo.Expression(expr=m.obj.expr)                  # (7.11)
    m.emis = pyo.Expression(expr=sum(g[f] * m.y[f] for f in m.S)
                            + sum(e[f, c] * m.x[f, c]
                                  for f in m.S for c in m.K))  # (7.12)
    m.obj.deactivate()
    return m


def _point(m) -> tuple[float, float, list[str]]:
    return (pyo.value(m.cost), pyo.value(m.emis),
            [f for f in m.S if pyo.value(m.y[f]) > 0.5])


def extreme(F, g, e, minimize: str) -> tuple:
    """Lexicographic optimum: best `minimize`, then best other."""
    m = _with_emissions(F, g, e)
    first, second = (m.cost, m.emis) if minimize == "cost" \
        else (m.emis, m.cost)
    m.o1 = pyo.Objective(expr=first)
    cfl.solve(m)
    best = pyo.value(first)
    m.o1.deactivate()
    m.keep = pyo.Constraint(expr=first <= best * (1 + 1e-7))
    m.o2 = pyo.Objective(expr=second)
    cfl.solve(m)
    return _point(m)


def epsilon_constraint(F, g, e, caps: list[float]) -> list[tuple]:
    """min cost s.t. emissions <= eps, then, at that cost, min
    emissions: the second solve breaks ties, so no point returned is
    weakly dominated by another plan of the same cost."""
    out = []
    for eps in caps:
        m = _with_emissions(F, g, e)
        m.cap_e = pyo.Constraint(expr=m.emis <= eps)          # (7.10)
        m.o = pyo.Objective(expr=m.cost)
        cfl.solve(m)
        best = pyo.value(m.cost)
        m.o.deactivate()
        m.tie = pyo.Constraint(expr=m.cost <= best + 1e-6 * abs(best))
        m.o2 = pyo.Objective(expr=m.emis)
        cfl.solve(m)
        out.append(_point(m))
    return out


def weighted_sum(F, g, e, prices: list[float]) -> list[tuple]:
    """min cost + price * emissions, price in USD per t CO2."""
    out = []
    for w in prices:
        m = _with_emissions(F, g, e)
        m.o = pyo.Objective(expr=m.cost + w * m.emis)         # (7.9)
        cfl.solve(m)
        out.append(_point(m))
    return out


def weighted_bound(F, g, e, w: float) -> float:
    """A proven lower bound on min cost + w * emissions over all
    feasible plans (the MIP solver's dual bound)."""
    m = _with_emissions(F, g, e)
    m.o = pyo.Objective(expr=m.cost + w * m.emis)
    return cfl.solve(m).bound


def nondominated(points: list[tuple], tol: float = 1e-6) -> list[tuple]:
    keep: list[tuple] = []
    for p in points:
        dominated = any(q[0] <= p[0] + tol and q[1] <= p[1] + tol
                        and (q[0] < p[0] - tol or q[1] < p[1] - tol)
                        for q in points)
        if not dominated and not any(abs(p[0] - k[0]) < 1e-3
                                     and abs(p[1] - k[1]) < 1e-6
                                     for k in keep):
            keep.append(p)
    return sorted(keep)


def price_interval(p: tuple, points: list[tuple]):
    """Carbon prices w >= 0 for which p minimizes cost + w*emissions
    over `points`; None if there are none (p is unsupported)."""
    lo, hi = 0.0, float("inf")
    for q in points:
        de, dc = p[1] - q[1], q[0] - p[0]      # need w*de <= dc
        if abs(de) < 1e-12:
            if dc < -1e-6:
                return None
        elif de > 0:
            hi = min(hi, dc / de)
        else:
            lo = max(lo, dc / de)
    return (lo, hi) if lo <= hi + 1e-9 else None
