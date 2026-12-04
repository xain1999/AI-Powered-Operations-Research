"""Scenario views of the production plan and their uncertainty."""
from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
import pyomo.environ as pyo

from .. import diagnose as dg
from ..agent.planning import SHIFT_HOURS, Scenario
from ..data.kestrelwood import PlantData
from ..models import plant_pyomo as pp
from ..models.solution import PlanSolution
from ..verify import plant_checks


@dataclass(frozen=True)
class PlanView:
    scenario: Scenario
    status: str
    verified: bool
    contribution: float          # [USD/month]
    shift_cost: float            # [USD/month]
    net: float                   # [USD/month]
    sold: dict[str, float]       # units over the month, by product
    # hours (used, regular capacity) by resource and week; any use
    # above regular capacity is overtime
    use: dict[tuple[str, int], tuple[float, float]]


def apply(D: PlantData, sc: Scenario) -> PlantData:
    d = {k: float(v) for k, v in D.d.items()}
    for ch in sc.demand_changes:
        d[ch.product, ch.week] *= ch.factor
    u = dict(D.u)
    for t in sc.shift_weeks:
        u["m", t] += SHIFT_HOURS
    return replace(D, d=d, u=u)  # type: ignore[arg-type]


def solve_view(D: PlantData, sc: Scenario) -> PlanView:
    D2 = apply(D, sc)
    m = pp.build(D2)
    rep = dg.solve(m)
    if not rep.optimal:
        raise RuntimeError(f"solver status {rep.status}")
    v = pyo.value
    plan = PlanSolution(rep.status, float(rep.objective or 0.0),
                        {k: v(x) for k, x in m.x.items()},
                        {k: v(x) for k, x in m.s.items()},
                        {k: v(x) for k, x in m.I.items()},
                        {k: v(x) for k, x in m.v.items()})
    ok = not plant_checks.feasibility(D2, plan)
    cost = sc.cost_per_shift * len(sc.shift_weeks)
    use = {(r, t): (sum(D2.a[r, p] * plan.x[p, t] for p in D2.c),
                    D2.u[r, t])
           for r in D2.o for t in D2.weeks}
    sold = {p: sum(plan.s[p, t] for t in D2.weeks) for p in D2.c}
    return PlanView(sc, rep.status, ok, plan.objective, cost,
                    plan.objective - cost, sold, use)


def uncertainty(D: PlantData, sc: Scenario, *, n: int = 200,
                cv: float = 0.10, seed: int = 2026) -> np.ndarray:
    """Gain in net contribution of `sc` over the plan without any
    change, when demand in every product-week is multiplied by an
    independent lognormal factor with mean 1 and coefficient of
    variation cv. Both plans are re-optimized for each draw."""
    rng = np.random.default_rng(seed)
    s = np.sqrt(np.log(1 + cv ** 2))
    gains = np.empty(n)
    for i in range(n):
        f = rng.lognormal(-s ** 2 / 2, s, size=len(D.d))
        Di = replace(D, d={k: v * fi for (k, v), fi  # type: ignore
                           in zip(D.d.items(), f, strict=True)})
        gains[i] = solve_view(Di, sc).net - solve_view(Di,
                                                       Scenario()).net
    return gains
