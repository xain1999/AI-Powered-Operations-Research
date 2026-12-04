"""Lot sizing with a space limit (Model 7.1): a convex NLP solved by
Ipopt and, independently, from its KKT conditions."""
from __future__ import annotations

import math

import pyomo.environ as pyo

from ..data.kestrelwood import LotData
from ..solvers import use_idaes_binaries


def solve_ipopt(L: LotData) -> dict[str, float]:
    use_idaes_binaries()
    m = pyo.ConcreteModel()
    m.P = pyo.Set(initialize=sorted(L.D))
    m.Q = pyo.Var(m.P, bounds=(1.0, None), initialize=100.0)
    m.cost = pyo.Objective(expr=sum(                           # (7.6)
        L.K[p] * L.D[p] / m.Q[p] + L.H[p] * m.Q[p] / 2 for p in m.P))
    m.space = pyo.Constraint(expr=sum(                         # (7.7)
        L.b[p] * m.Q[p] / 2 for p in m.P) <= L.V)
    m.dual = pyo.Suffix(direction=pyo.Suffix.IMPORT)
    res = pyo.SolverFactory("ipopt").solve(m)
    assert str(res.solver.termination_condition) == "optimal"
    out = {p: pyo.value(m.Q[p]) for p in m.P}
    out["lambda"] = -m.dual[m.space]   # dual = d(cost)/d(V) <= 0
    return out


def solve_kkt(L: LotData, tol: float = 1e-10) -> dict[str, float]:
    """Q_p(lam) = max(1, sqrt(2 K_p D_p / (H_p + lam b_p))), the KKT
    solution with the bound Q_p >= 1 of Model 7.1; find lam >= 0 with
    the space constraint tight, or lam = 0 if it is slack."""
    def Q(lam):
        return {p: max(1.0, math.sqrt(2 * L.K[p] * L.D[p]
                                      / (L.H[p] + lam * L.b[p])))
                for p in L.D}

    def used(lam):
        return sum(L.b[p] * q / 2 for p, q in Q(lam).items())

    smallest = sum(L.b[p] / 2 for p in L.D)       # every Q_p = 1
    if smallest > L.V:
        raise ValueError(f"infeasible: lots of one unit need "
                         f"{smallest:g} m2, V = {L.V:g}")
    if used(0.0) <= L.V:
        return Q(0.0) | {"lambda": 0.0}
    if smallest == L.V:              # tight only when every Q_p = 1
        lam = max((2 * L.K[p] * L.D[p] - L.H[p]) / L.b[p] for p in L.D)
        return Q(lam) | {"lambda": lam}
    lo, hi = 0.0, 1.0
    while used(hi) > L.V:
        hi *= 2
    while hi - lo > tol:
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if used(mid) > L.V else (lo, mid)
    return Q(hi) | {"lambda": hi}


def total_cost(L: LotData, Q: dict[str, float]) -> float:
    return sum(L.K[p] * L.D[p] / Q[p] + L.H[p] * Q[p] / 2 for p in L.D)
