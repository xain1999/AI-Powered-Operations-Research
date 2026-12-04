"""Independent checks of a distribution plan (Chapter 18). Stock is
recomputed from the starting stock and the shipments, with the
one-week lead time applied here, not read from the model."""
from __future__ import annotations

from dataclasses import dataclass

from ..data.kestrelwood import SupplyData

TOL = 1e-6


@dataclass(frozen=True)
class Plan:
    p: dict      # (f, k, t) produced
    q: dict      # (f, k, j, t) sent
    n: dict      # (k, j, t) trucks
    y: dict      # (f, j, r, t) delivered


def stock(S: SupplyData, plan: Plan) -> dict:
    out, T = {}, S.weeks
    for f in S.families:
        for j in S.dcs:
            level = S.init[f, j]
            for t in T:
                arrive = (S.transit[f, j] if t == T[0] else
                          sum(plan.q[f, k, j, t - 1] for k in S.plants))
                level += arrive - sum(plan.y[f, j, r, t]
                                      for r in S.regions)
                out[f, j, t] = level
    return out


def feasibility(S: SupplyData, plan: Plan) -> list[str]:
    bad: list[str] = []
    F, K, J, R, T = S.families, S.plants, S.dcs, S.regions, S.weeks
    for name, table in (("p", plan.p), ("q", plan.q), ("n", plan.n),
                        ("y", plan.y)):
        bad += [f"{name}{k} = {v:.3f} < 0" for k, v in table.items()
                if v < -TOL]
    for (k, j, t), v in plan.n.items():
        if abs(v - round(v)) > TOL:
            bad.append(f"trucks {k}-{j} week {t}: {v:.3f}, not whole")
    for k in K:
        for t in T:
            made = sum(plan.p[f, k, t] for f in F)
            if made > S.prod_cap[k] + TOL:
                bad.append(f"plant {k} week {t}: {made:.1f} > "
                           f"{S.prod_cap[k]:.0f}")
            for f in F:
                sent = sum(plan.q[f, k, j, t] for j in J)
                if abs(sent - plan.p[f, k, t]) > TOL:
                    made = plan.p[f, k, t]
                    bad.append(f"plant {k} {f} week {t}: sent "
                               f"{sent:.1f}, made {made:.1f}")
            for j in J:
                load = sum(plan.q[f, k, j, t] for f in F)
                if load > S.truck_cap * plan.n[k, j, t] + TOL:
                    bad.append(f"lane {k}-{j} week {t}: {load:.1f} "
                               f"pallets on {plan.n[k, j, t]:.2f} "
                               "trucks")
    level = stock(S, plan)
    for (f, j, t), v in level.items():
        if v < S.safety[f, j] - TOL:
            bad.append(f"stock {f} at {j} week {t}: {v:.1f} < safety "
                       f"{S.safety[f, j]:.0f}")
    for f in F:
        for j in J:
            if level[f, j, T[-1]] < S.init[f, j] - TOL:
                bad.append(f"end stock {f} at {j}: "
                           f"{level[f, j, T[-1]]:.1f} < "
                           f"{S.init[f, j]:.0f}")
    for j in J:
        for t in T:
            out = sum(plan.y[f, j, r, t] for f in F for r in R)
            if out > S.throughput[j] + TOL:
                bad.append(f"{j} week {t}: ships {out:.1f} > "
                           f"{S.throughput[j]:.0f}")
            held = sum(level[f, j, t] for f in F)
            if held > S.storage[j] + TOL:
                bad.append(f"{j} week {t}: holds {held:.1f} > "
                           f"{S.storage[j]:.0f}")
    for (f, r, t), d in S.demand.items():
        got = sum(plan.y[f, j, r, t] for j in J)
        if abs(got - d) > TOL:
            bad.append(f"region {r} {f} week {t}: {got:.1f} of {d}")
    return bad


def cost(S: SupplyData, plan: Plan) -> float:
    level = stock(S, plan)
    return (sum(S.prod_cost[f, k] * v
                for (f, k, _), v in plan.p.items())
            + sum(S.truck_cost[k, j] * v
                  for (k, j, _), v in plan.n.items())
            + sum(S.out_cost[j, r] * v
                  for (_, j, r, _), v in plan.y.items())
            + sum(S.hold[f] * v for (f, _, _), v in level.items()))
