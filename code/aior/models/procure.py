"""Chapter 21: casting procurement with all-units quantity discounts,
lead times, supplier capacity and storage (Model 21.1)."""
from __future__ import annotations

from dataclasses import dataclass

import pyomo.environ as pyo

from .. import diagnose as dg
from ..project.intake import ProcureData


@dataclass(frozen=True)
class Plan:
    orders: dict[tuple[str, str, int], float]  # (i, s, t placed) unit
    objective: float | None                    # as the model reports


def lines(D: ProcureData) -> list[tuple[str, str, int]]:
    """Order lines (i, s, t) whose delivery falls within the horizon."""
    T = len(D.weeks)
    return [(i, s, t) for i in D.items for s in D.suppliers
            for t in D.weeks if t + D.lead[s] <= T]


def build(D: ProcureData, *, tier_floor: bool = True,
          arrive_after: int = 0, integer: bool = True,
          storage: float | None = None,
          closed: tuple[str, ...] = (),
          max_share: dict[str, float] | None = None,
          protect: tuple[str, ...] = ()) -> pyo.ConcreteModel:
    """Model 21.1. tier_floor=False drops the lower break of each tier
    and arrive_after shifts deliveries (both only to replay the
    drafts of Section 21.4); closed lists suppliers not used;
    max_share caps a supplier's share of all units ordered; with
    protect, stock stays non-negative if any one delivery from those
    suppliers is lost."""
    L = [x for x in lines(D) if x[1] not in closed]
    K = [(i, s, t, k) for (i, s, t) in L
         for k in range(len(D.tiers[s, i]))]
    price = {x: D.tiers[x[1], x[0]][x[3]][1] for x in K}
    low = {x: D.tiers[x[1], x[0]][x[3]][0] for x in K}

    def high(i: str, s: str, k: int) -> float:
        """Tier k covers [break k, break k+1 - 1] for whole units, so
        every quantity has exactly one tier; the last ends at the
        capacity."""
        tier = D.tiers[s, i]
        if k + 1 == len(tier):
            return D.cap[s]
        return tier[k + 1][0] - (1 if integer else 0)

    m = pyo.ConcreteModel()
    m.q = pyo.Var(K, within=pyo.NonNegativeIntegers if integer
                  else pyo.NonNegativeReals)            # [unit]
    m.z = pyo.Var(K, within=pyo.Binary)                 # tier chosen
    m.o = pyo.Var(D.suppliers, D.weeks, within=pyo.Binary)  # order
    m.I = pyo.Var(D.items, D.weeks, within=pyo.NonNegativeReals)

    m.buy = pyo.Expression(expr=sum(price[x] * m.q[x] for x in K))
    m.fixed = pyo.Expression(expr=sum(
        D.order_cost[s] * m.o[s, t] for s in D.suppliers
        for t in D.weeks))
    m.holding = pyo.Expression(expr=sum(
        D.hold[i] * m.I[i, t] for i in D.items for t in D.weeks))
    m.cost = pyo.Objective(expr=m.buy + m.fixed + m.holding)

    # all-units discount: tier k prices the whole quantity, which
    # must then lie from its break to high(i, s, k)
    m.top = pyo.Constraint(K, rule=lambda m, i, s, t, k:
                           m.q[i, s, t, k]
                           <= high(i, s, k) * m.z[i, s, t, k])
    if tier_floor:
        m.floor = pyo.Constraint(K, rule=lambda m, i, s, t, k:
                                 m.q[i, s, t, k]
                                 >= low[i, s, t, k] * m.z[i, s, t, k])
    m.one = pyo.Constraint(L, rule=lambda m, i, s, t: sum(
        m.z[i, s, t, k] for k in range(len(D.tiers[s, i])))
        <= m.o[s, t])
    m.capacity = pyo.Constraint(
        D.suppliers, D.weeks, rule=lambda m, s, t:
        sum(m.q[x] for x in K if x[1] == s and x[2] == t)
        <= D.cap[s] * m.o[s, t])

    def arrivals(i: str, t: int):
        return sum(m.q[x] for x in K if x[0] == i
                   and x[2] + D.lead[x[1]] - arrive_after == t)

    def balance(m, i, t):
        prev = D.start[i] if t == 1 else m.I[i, t - 1]
        return m.I[i, t] == prev + D.transit.get((i, t), 0.0) \
            + arrivals(i, t) - D.demand[i, t]
    m.bal = pyo.Constraint(D.items, D.weeks, rule=balance)
    m.safe = pyo.Constraint(D.items, D.weeks, rule=lambda m, i, t:
                            m.I[i, t] >= D.safety[i])
    V = D.storage if storage is None else storage
    m.store = pyo.Constraint(D.weeks, rule=lambda m, t: sum(
        D.volume[i] * m.I[i, t] for i in D.items) <= V)

    total = sum(m.q[x] for x in K)
    share = max_share or {}
    m.share = pyo.Constraint(list(share), rule=lambda m, s:
                             sum(m.q[x] for x in K if x[1] == s)
                             <= share[s] * total)
    lost = [(i, s, w, t) for (i, s, w) in L if s in protect
            for t in D.weeks if t >= w + D.lead[s]]
    m.robust = pyo.Constraint(lost, rule=lambda m, i, s, w, t:
                              m.I[i, t] - sum(
                                  m.q[i, s, w, k] for k in
                                  range(len(D.tiers[s, i]))) >= 0)
    return m


def plan_of(m: pyo.ConcreteModel) -> Plan:
    orders: dict[tuple[str, str, int], float] = {}
    for (i, s, t, _k), v in m.q.items():
        x = pyo.value(v) or 0.0
        if x > 1e-6:
            orders[i, s, t] = orders.get((i, s, t), 0.0) + x
    return Plan(orders, pyo.value(m.cost))


def solve(D: ProcureData, **kw) -> tuple[dg.Report, Plan | None]:
    m = build(D, **kw)
    rep = dg.solve(m, time_limit=300, mip_gap=1e-6)
    return rep, plan_of(m) if rep.objective is not None else None
