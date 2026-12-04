"""Chapter 20: shift scheduling as set covering, and a finishing
plan in which production lots and opened shifts are chosen together
(Model 20.1) or one after the other."""
from __future__ import annotations

import pyomo.environ as pyo

from .. import diagnose as dg
from ..data.kestrelwood import FinishData


def cover(req: list[int], length: int = 8, cyclic: bool = False,
          integer: bool = True) -> dict:
    """Minimum number of shifts of `length` hours, one start per hour,
    covering req[h] people in every hour h of a day. Without cyclic,
    shifts must end by midnight."""
    H = len(req)
    starts = range(H) if cyclic else range(H - length + 1)

    def covers(s: int, h: int) -> bool:
        return (h - s) % H < length if cyclic else s <= h < s + length

    m = pyo.ConcreteModel()
    m.x = pyo.Var(starts, within=pyo.NonNegativeIntegers if integer
                  else pyo.NonNegativeReals)
    m.obj = pyo.Objective(expr=sum(m.x[s] for s in starts))
    m.c = pyo.Constraint(range(H), rule=lambda m, h: sum(
        m.x[s] for s in starts if covers(s, h)) >= req[h])
    rep = dg.solve(m)
    return {"status": rep.status, "shifts": rep.objective,
            "x": {s: pyo.value(m.x[s]) for s in starts}}


def wage(F: FinishData, s: str, t: int) -> float:
    """Crew cost of shift s on day t [USD]."""
    w = F.crew * F.wage[s]
    return w * F.weekend if t % 7 in (6, 0) else w


def build(F: FinishData, open_fixed: dict | None = None,
          labour: bool = True, headcount: int | None = None,
          full_run: int | None = None) -> pyo.ConcreteModel:
    """Model 20.1. With labour=False shift costs and capacity are
    ignored (the 'production first' plan); with open_fixed the
    opened shifts are given; with headcount, no seven consecutive
    days may need more than five shifts per operator; full_run caps
    the number of consecutive days on which all shifts run."""
    P, T, S = F.products, F.days, F.shifts
    m = pyo.ConcreteModel()
    m.x = pyo.Var(P, T, within=pyo.NonNegativeReals)   # [unit]
    m.I = pyo.Var(P, T, within=pyo.NonNegativeReals)   # [unit]
    m.y = pyo.Var(P, T, within=pyo.Binary)             # setup
    m.o = pyo.Var(S, T, within=pyo.Binary)             # shift open
    # a lot never exceeds a day's capacity, nor what is still needed:
    # the remaining demand plus the end stock
    big = {(p, t): min(3 * F.shift_h / F.hours[p],
                       sum(F.demand[p, u] for u in T if u >= t)
                       + F.init[p]) for p in P for t in T}
    m.cost = pyo.Objective(expr=(
        sum(F.setup_cost[p] * m.y[p, t] + F.hold[p] * m.I[p, t]
            for p in P for t in T)
        + (sum(wage(F, s, t) * m.o[s, t] for s in S for t in T)
           if labour else 0)))
    m.bal = pyo.Constraint(P, T, rule=lambda m, p, t: m.I[p, t] == (
        F.init[p] if t == T[0] else m.I[p, t - 1])
        + m.x[p, t] - F.demand[p, t])
    m.end = pyo.Constraint(P, rule=lambda m, p:
                           m.I[p, T[-1]] >= F.init[p])
    m.link = pyo.Constraint(P, T, rule=lambda m, p, t:
                            m.x[p, t] <= big[p, t] * m.y[p, t])
    m.cap = pyo.Constraint(T, rule=lambda m, t: sum(
        F.hours[p] * m.x[p, t] + F.setup_h[p] * m.y[p, t] for p in P)
        <= F.shift_h * sum(m.o[s, t] for s in S))
    # shifts differ only in wage (D < E < N), so the cheapest are
    # opened first: this removes equivalent solutions
    order = sorted(S, key=lambda s: F.wage[s])
    m.order = pyo.Constraint(range(len(S) - 1), T, rule=lambda m, i, t:
                             m.o[order[i], t] >= m.o[order[i + 1], t])
    if headcount is not None:
        starts = [t for t in T if t + 6 in T]
        m.people = pyo.Constraint(starts, rule=lambda m, t0: (
            F.crew * sum(m.o[s, t] for s in S
                         for t in range(t0, t0 + 7)) <= 5 * headcount))
    if full_run is not None:                 # night opens last
        last, k = order[-1], full_run
        starts = [t for t in T if t + k in T]
        m.full = pyo.Constraint(starts, rule=lambda m, t0: sum(
            m.o[last, t] for t in range(t0, t0 + k + 1)) <= k)
    if open_fixed is not None:
        for (s, t), v in open_fixed.items():
            m.o[s, t].fix(v)
    elif not labour:
        for s in S:
            for t in T:
                m.o[s, t].fix(1)
    return m


def cheapest_shifts(F: FinishData, hours: dict[int, float]) -> dict:
    """Open the cheapest shifts that cover each day's hours."""
    out = {}
    for t in F.days:
        need = 0
        while need * F.shift_h < hours[t] - 1e-9:
            need += 1
        order = sorted(F.shifts, key=lambda s: F.wage[s])
        for i, s in enumerate(order):
            out[s, t] = 1 if i < need else 0
    return out


def solve(F: FinishData, integrated: bool = True,
          gap: float = 1e-6, headcount: int | None = None,
          full_run: int | None = None) -> dict:
    """Integrated plan, or production first and shifts after."""
    if integrated:
        m = build(F, headcount=headcount, full_run=full_run)
    else:
        first = build(F, labour=False)
        dg.solve(first, mip_gap=gap)
        used = {t: sum(F.hours[p] * pyo.value(first.x[p, t])
                       + F.setup_h[p] * pyo.value(first.y[p, t])
                       for p in F.products) for t in F.days}
        m = build(F, open_fixed=cheapest_shifts(F, used),
                  headcount=headcount)
    rep = dg.solve(m, time_limit=300, mip_gap=gap)
    if rep.objective is None:
        return {"status": rep.status}
    v = pyo.value
    parts = {
        "shifts": sum(wage(F, s, t) * round(v(m.o[s, t]))
                      for s in F.shifts for t in F.days),
        "setups": sum(F.setup_cost[p] * round(v(m.y[p, t]))
                      for p in F.products for t in F.days),
        "holding": sum(F.hold[p] * v(m.I[p, t])
                       for p in F.products for t in F.days)}
    return {"status": rep.status, "gap": rep.gap, "model": m,
            "parts": parts, "total": sum(parts.values()),
            "open": {(s, t): round(v(m.o[s, t])) for s in F.shifts
                     for t in F.days}}
