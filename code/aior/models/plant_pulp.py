"""Model 4.1 in PuLP 4 (pip install "pulp>=4" highspy). PuLP 4
changed its API: variables are created with prob.add_variable(...)
or prob.add_variable_dicts(...), not with LpVariable(...)."""
from __future__ import annotations

import pulp

from ..data.kestrelwood import PlantData
from .solution import PlanSolution


def solve(D: PlantData) -> PlanSolution:
    P, R, T = sorted(D.c), sorted(D.o), D.weeks
    PT = [(p, t) for p in P for t in T]
    RT = [(r, t) for r in R for t in T]
    prob = pulp.LpProblem("plant1", pulp.LpMaximize)
    x = prob.add_variable_dicts("x", PT, lowBound=0)
    s = prob.add_variable_dicts("s", PT, lowBound=0)
    I = prob.add_variable_dicts("I", PT, lowBound=0)
    v = prob.add_variable_dicts("v", RT, lowBound=0)

    prob += pulp.lpSum(D.c[p] * s[p, t] - D.h[p] * D.delta * I[p, t]
                       for p, t in PT) \
        - pulp.lpSum(D.k[r] * v[r, t] for r, t in RT)
    for r, t in RT:
        prob += (pulp.lpSum(D.a[r, p] * x[p, t] for p in P) - v[r, t]
                 <= D.u[r, t], f"cap_{r}_{t}")
        prob += (v[r, t] <= D.o[r], f"ot_{r}_{t}")
    for p, t in PT:
        prev = I[p, t - 1] if t > T[0] else 0
        rhs = -D.I0[p] if t == T[0] else 0
        prob += (x[p, t] - s[p, t] - I[p, t] + prev == rhs,
                 f"bal_{p}_{t}")
        prob += (s[p, t] <= D.d[p, t], f"ceil_{p}_{t}")
        prob += (s[p, t] >= D.l[p, t], f"contract_{p}_{t}")
    for t in T:
        prob += (pulp.lpSum(D.b[p] * I[p, t] for p in P) <= D.W,
                 f"space_{t}")
    for p in P:
        prob += (I[p, T[-1]] >= D.I0[p], f"endstock_{p}")

    stats = prob.solve(pulp.HiGHS(msg=False))
    objective = pulp.value(prob.objective)
    if stats.status_str != "Optimal" or objective is None:
        raise RuntimeError(f"PuLP/HiGHS returned {stats.status_str}")
    get = {k: var.value() for k, var in x.items()}
    return PlanSolution(
        status=stats.status_str, objective=objective,
        x=get, s={k: w.value() for k, w in s.items()},
        I={k: w.value() for k, w in I.items()},
        v={k: w.value() for k, w in v.items()})
