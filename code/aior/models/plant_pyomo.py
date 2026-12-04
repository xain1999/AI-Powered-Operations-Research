"""Model 4.1 in Pyomo, solved with HiGHS (pip install pyomo highspy).
Every constraint keeps variables on the left and data on the right,
so each dual is d(objective)/d(right-hand side)."""
from __future__ import annotations

import pyomo.environ as pyo

from ..data.kestrelwood import PlantData
from .solution import PlanSolution


def build(D: PlantData) -> pyo.ConcreteModel:
    m = pyo.ConcreteModel("plant1")
    m.P = pyo.Set(initialize=sorted(D.c), ordered=True)
    m.R = pyo.Set(initialize=sorted(D.o), ordered=True)
    m.T = pyo.Set(initialize=D.weeks, ordered=True)
    T_last = D.weeks[-1]
    nn = pyo.NonNegativeReals
    m.x = pyo.Var(m.P, m.T, within=nn)          # [unit]
    m.s = pyo.Var(m.P, m.T, within=nn)          # [unit]
    m.I = pyo.Var(m.P, m.T, within=nn)          # [unit]
    m.v = pyo.Var(m.R, m.T, within=nn)          # [h]

    m.obj = pyo.Objective(sense=pyo.maximize, expr=sum(   # (4.1)
        sum(D.c[p] * m.s[p, t] - D.h[p] * D.delta * m.I[p, t]
            for p in m.P) - sum(D.k[r] * m.v[r, t] for r in m.R)
        for t in m.T))

    m.cap = pyo.Constraint(m.R, m.T, rule=lambda m, r, t:    # (4.2)
        sum(D.a[r, p] * m.x[p, t] for p in m.P) - m.v[r, t]
        <= D.u[r, t])
    m.ot = pyo.Constraint(m.R, m.T, rule=lambda m, r, t:     # (4.3)
        m.v[r, t] <= D.o[r])

    def balance(m, p, t):                                    # (4.4)
        prev = m.I[p, t - 1] if t > m.T.first() else 0
        rhs = -D.I0[p] if t == m.T.first() else 0
        return m.x[p, t] - m.s[p, t] - m.I[p, t] + prev == rhs
    m.bal = pyo.Constraint(m.P, m.T, rule=balance)

    m.ceil = pyo.Constraint(m.P, m.T, rule=lambda m, p, t:   # (4.5)
        m.s[p, t] <= D.d[p, t])
    m.contract = pyo.Constraint(m.P, m.T, rule=lambda m, p, t:
        m.s[p, t] >= D.l[p, t])
    m.space = pyo.Constraint(m.T, rule=lambda m, t:          # (4.6)
        sum(D.b[p] * m.I[p, t] for p in m.P) <= D.W)
    m.endstock = pyo.Constraint(m.P, rule=lambda m, p:       # (4.7)
        m.I[p, T_last] >= D.I0[p])
    m.dual = pyo.Suffix(direction=pyo.Suffix.IMPORT)
    return m


def solve(D: PlantData, model: pyo.ConcreteModel | None = None
          ) -> PlanSolution:
    m = model if model is not None else build(D)
    res = pyo.SolverFactory("appsi_highs").solve(m)
    status = str(res.solver.termination_condition)
    val = pyo.value
    names = ["cap", "ot", "bal", "ceil", "contract", "space",
             "endstock"]
    duals = {(n, i if isinstance(i, tuple) else (i,)): m.dual[c]
             for n in names for i, c in getattr(m, n).items()}
    return PlanSolution(
        status=status, objective=val(m.obj),
        x={k: val(v) for k, v in m.x.items()},
        s={k: val(v) for k, v in m.s.items()},
        I={k: val(v) for k, v in m.I.items()},
        v={k: val(v) for k, v in m.v.items()},
        duals=duals)
