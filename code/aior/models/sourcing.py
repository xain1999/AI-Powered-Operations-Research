"""Sourcing with volume discounts (Model 7.3): minimize a concave cost
over a polytope. Nonconvex: local solvers stop at local minima."""
from __future__ import annotations

from itertools import product

import pyomo.environ as pyo

from ..data.kestrelwood import SupplierData
from ..solvers import use_idaes_binaries

SHIFT = 1e-6        # keeps the derivative of q^0.8 finite at q = 0


def cost(S: SupplierData, q: dict[str, float]) -> float:
    return sum(S.a[s] * (q[s] + SHIFT) ** S.exponent for s in S.a)


def _model(S: SupplierData) -> pyo.ConcreteModel:
    m = pyo.ConcreteModel()
    m.S = pyo.Set(initialize=list(S.a))
    m.q = pyo.Var(m.S, bounds=lambda m, s: (0.0, S.cap[s]))
    m.cost = pyo.Objective(expr=sum(
        S.a[s] * (m.q[s] + SHIFT) ** S.exponent for s in m.S))
    m.need = pyo.Constraint(expr=sum(m.q[s] for s in m.S) == S.need)
    return m


def solve(S: SupplierData, solver: str,
          start: dict[str, float] | None = None) -> dict:
    """solver = "ipopt" (local) or "couenne" (global)."""
    use_idaes_binaries()
    m = _model(S)
    for s, v in (start or {}).items():
        m.q[s].value = v
    res = pyo.SolverFactory(solver).solve(m)
    return {"status": str(res.solver.termination_condition),
            "q": {s: pyo.value(m.q[s]) for s in m.S},
            "cost": pyo.value(m.cost)}


def vertices(S: SupplierData) -> list[dict[str, float]]:
    """Every vertex of {sum q = need, 0 <= q <= cap}: all suppliers but
    one at a bound, the remaining one absorbing the difference."""
    names, out = list(S.a), []
    for free in names:
        others = [s for s in names if s != free]
        for levels in product(*[(0.0, S.cap[s]) for s in others]):
            q = dict(zip(others, levels, strict=True))
            q[free] = S.need - sum(levels)
            if -1e-9 <= q[free] <= S.cap[free] + 1e-9 and q not in out:
                out.append(q)
    return out
