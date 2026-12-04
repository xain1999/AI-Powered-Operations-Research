"""Model 18.1: multi-period, multi-echelon distribution plan. Plants
produce pallets of two product families and ship them by full truck
to distribution centres (one-week lead time); centres hold stock and
serve regions by pallet freight. Minimizes production, truck,
outbound and holding cost over the horizon."""
from __future__ import annotations

import pyomo.environ as pyo

from ..data.kestrelwood import SupplyData


def build(S: SupplyData, integer_trucks: bool = True
          ) -> pyo.ConcreteModel:
    m = pyo.ConcreteModel("supply")
    F, K, J, R, T = S.families, S.plants, S.dcs, S.regions, S.weeks
    nn = pyo.NonNegativeReals
    m.p = pyo.Var(F, K, T, within=nn)             # produced [pallet]
    m.q = pyo.Var(F, K, J, T, within=nn)          # sent [pallet]
    m.n = pyo.Var(K, J, T, within=pyo.NonNegativeIntegers
                  if integer_trucks else nn)      # trucks [truck]
    m.y = pyo.Var(F, J, R, T, within=nn)          # delivered [pallet]
    m.I = pyo.Var(F, J, T, within=nn)             # stock [pallet]

    m.cost = pyo.Objective(expr=(
        sum(S.prod_cost[f, k] * m.p[f, k, t]
            for f in F for k in K for t in T)
        + sum(S.truck_cost[k, j] * m.n[k, j, t]
              for k in K for j in J for t in T)
        + sum(S.out_cost[j, r] * m.y[f, j, r, t]
              for f in F for j in J for r in R for t in T)
        + sum(S.hold[f] * m.I[f, j, t]
              for f in F for j in J for t in T)))

    m.cap = pyo.Constraint(K, T, rule=lambda m, k, t:
                           sum(m.p[f, k, t] for f in F)
                           <= S.prod_cap[k])
    m.ship = pyo.Constraint(F, K, T, rule=lambda m, f, k, t:
                            m.p[f, k, t]
                            == sum(m.q[f, k, j, t] for j in J))
    m.truck = pyo.Constraint(K, J, T, rule=lambda m, k, j, t:
                             sum(m.q[f, k, j, t] for f in F)
                             <= S.truck_cap * m.n[k, j, t])

    def arrive(m, f, j, t):        # sent last week, or in transit
        if t == T[0]:
            return S.transit[f, j]
        return sum(m.q[f, k, j, t - 1] for k in K)

    def balance(m, f, j, t):
        prev = S.init[f, j] if t == T[0] else m.I[f, j, t - 1]
        return (m.I[f, j, t] == prev + arrive(m, f, j, t)
                - sum(m.y[f, j, r, t] for r in R))
    m.bal = pyo.Constraint(F, J, T, rule=balance)
    m.serve = pyo.Constraint(F, R, T, rule=lambda m, f, r, t:
                             sum(m.y[f, j, r, t] for j in J)
                             == S.demand[f, r, t])
    m.thru = pyo.Constraint(J, T, rule=lambda m, j, t:
                            sum(m.y[f, j, r, t] for f in F for r in R)
                            <= S.throughput[j])
    m.space = pyo.Constraint(J, T, rule=lambda m, j, t:
                             sum(m.I[f, j, t] for f in F)
                             <= S.storage[j])
    m.safety = pyo.Constraint(F, J, T, rule=lambda m, f, j, t:
                              m.I[f, j, t] >= S.safety[f, j])
    m.end = pyo.Constraint(F, J, rule=lambda m, f, j:
                           m.I[f, j, T[-1]] >= S.init[f, j])
    return m


def plan_of(m: pyo.ConcreteModel):
    """The solution as plain dictionaries, for the checker."""
    from ..verify.supply_checks import Plan
    v = pyo.value
    return Plan({k: v(x) for k, x in m.p.items()},
                {k: v(x) for k, x in m.q.items()},
                {k: v(x) for k, x in m.n.items()},
                {k: v(x) for k, x in m.y.items()})
