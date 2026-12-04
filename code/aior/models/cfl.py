"""Capacitated facility location (Model 6.1) in Pyomo with HiGHS.
`strong=True` adds the disaggregated linking constraints (6.8)."""
from __future__ import annotations

from dataclasses import dataclass

import pyomo.environ as pyo

from ..data.kestrelwood import FacilityData


def build(F: FacilityData, strong: bool = True,
          relax: bool = False) -> pyo.ConcreteModel:
    m = pyo.ConcreteModel("cfl")
    m.S = pyo.Set(initialize=F.sites, ordered=True)
    m.K = pyo.Set(initialize=F.customers, ordered=True)
    m.y = pyo.Var(m.S, within=pyo.UnitInterval if relax
                  else pyo.Binary)                       # open site
    m.x = pyo.Var(m.S, m.K, within=pyo.NonNegativeReals)  # unit/year
    m.obj = pyo.Objective(expr=sum(F.fixed[f] * m.y[f] for f in m.S)
                          + sum(F.cost[f, c] * m.x[f, c]
                                for f in m.S for c in m.K))
    m.demand = pyo.Constraint(m.K, rule=lambda m, c:        # (6.6)
        sum(m.x[f, c] for f in m.S) == F.demand[c])
    m.cap = pyo.Constraint(m.S, rule=lambda m, f:           # (6.7)
        sum(m.x[f, c] for c in m.K) <= F.capacity[f] * m.y[f])
    if strong:                                               # (6.8)
        m.link = pyo.Constraint(m.S, m.K, rule=lambda m, f, c:
            m.x[f, c] <= min(F.demand[c], F.capacity[f]) * m.y[f])
    return m


@dataclass
class CFLResult:
    status: str
    objective: float
    bound: float               # best proven lower bound
    nodes: int                 # branch-and-bound nodes
    open_sites: list[str]
    flows: dict[tuple[str, str], float]


def solve(m: pyo.ConcreteModel, time_limit: float = 120.0
          ) -> CFLResult:
    opt = pyo.SolverFactory("appsi_highs")
    opt.config.time_limit = time_limit
    res = opt.solve(m)                    # loads the best solution
    status = str(res.solver.termination_condition)
    info = opt._solver_model.getInfo()   # the underlying highspy.Highs
    is_mip = any(v.is_binary() for v in m.y.values())
    return CFLResult(
        status=status,
        objective=pyo.value(m.obj),
        bound=info.mip_dual_bound if is_mip else pyo.value(m.obj),
        nodes=int(info.mip_node_count) if is_mip else 0,
        open_sites=[f for f in m.S if pyo.value(m.y[f]) > 0.5],
        flows={k: pyo.value(v) for k, v in m.x.items()
               if pyo.value(v) > 1e-6})


def add_min_shipment(m: pyo.ConcreteModel, F: FacilityData,
                     lot: float, M: float | None = None) -> None:
    """Either x[f,c] == 0 or x[f,c] >= lot: the minimum-lot extension
    (6.9)-(6.11) of Model 6.1.
    M=None derives each big-M from bounds: M[f,c] = min(d_c, q_f)."""
    def big_m(f, c):
        return min(F.demand[c], F.capacity[f]) if M is None else M
    m.z = pyo.Var(m.S, m.K, within=pyo.Binary)       # f serves c
    m.upper = pyo.Constraint(m.S, m.K, rule=lambda m, f, c:   # (6.9)
        m.x[f, c] <= big_m(f, c) * m.z[f, c])
    m.lower = pyo.Constraint(m.S, m.K, rule=lambda m, f, c:   # (6.10)
        m.x[f, c] >= lot * m.z[f, c])
    m.zy = pyo.Constraint(m.S, m.K, rule=lambda m, f, c:      # (6.11)
        m.z[f, c] <= m.y[f])
    m.big_m = {(f, c): big_m(f, c) for f in m.S for c in m.K}
