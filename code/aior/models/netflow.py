"""Network flow models (Chapter 10): min-cost flow as an LP over the
node-arc incidence matrix (SciPy/HiGHS) and with NetworkX's network
simplex, and a fixed-charge network-design MILP."""
from __future__ import annotations

from dataclasses import dataclass, replace

import networkx as nx
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, linprog, milp
from scipy.sparse import csr_array, lil_array

from ..data.kestrelwood import RoadNetwork

Arc = tuple[str, str]


@dataclass
class FlowResult:
    method: str
    cost: float                       # USD
    flow: dict[Arc, float]
    potential: dict[str, float] | None = None   # USD/unit, LP only


def incidence(N: RoadNetwork) -> csr_array:
    """A[i, a] = +1 if arc a leaves node i, -1 if it enters it."""
    row = {n: i for i, n in enumerate(N.nodes)}
    A = lil_array((len(N.nodes), len(N.arcs)))
    for a, (u, v) in enumerate(N.arcs):
        A[row[u], a], A[row[v], a] = 1, -1
    return csr_array(A)


def lp(N: RoadNetwork) -> FlowResult:
    """min c'x  s.t.  A x = b  (outflow - inflow = b),  0 <= x <= u."""
    c = np.array([N.cost[a] for a in N.arcs]) / 100     # USD/unit
    res = linprog(c, A_eq=incidence(N),
                  b_eq=[N.b[n] for n in N.nodes],
                  bounds=[(0, N.cap[a]) for a in N.arcs],
                  method="highs")
    if res.status != 0:
        raise RuntimeError(res.message)
    return FlowResult("LP (HiGHS)", float(res.fun),
                      dict(zip(N.arcs, res.x, strict=True)),
                      dict(zip(N.nodes, res.eqlin.marginals,
                               strict=True)))


def network_simplex(N: RoadNetwork) -> FlowResult:
    """NetworkX convention: demand = inflow - outflow = -b."""
    G = nx.DiGraph()
    for n in N.nodes:
        G.add_node(n, demand=-N.b[n])
    for a in N.arcs:
        G.add_edge(*a, weight=N.cost[a], capacity=N.cap[a])
    cents, fd = nx.network_simplex(G)
    flow = {(u, v): float(fd[u][v]) for u, v in N.arcs}
    return FlowResult("NetworkX", cents / 100, flow)


def design(N: RoadNetwork, cand: list[Arc], fixed: dict[Arc, float],
           cap: int, relax: bool = False,
           time_limit: float = 60) -> tuple[float, set[Arc]]:
    """Choose candidate roads (both directions, fixed cost f in USD per
    year, capacity cap per direction) to minimize fixed + flow cost."""
    both = [(u, v) for u, v in cand] + [(v, u) for u, v in cand]
    cost = dict(N.cost)
    for u, v in cand:                     # new roads: nearly straight
        cost[u, v] = cost[v, u] = new_road_cents(N, u, v)
    M = replace(N, arcs=N.arcs + both, cost=cost,
                cap=N.cap | {a: cap for a in both})
    n_x, n_y = len(M.arcs), len(cand)
    c = np.r_[[M.cost[a] / 100 for a in M.arcs],
              [fixed[a] for a in cand]]
    A = incidence(M)
    rows = [LinearConstraint(
        np.c_[A.toarray(), np.zeros((len(M.nodes), n_y))],
        [M.b[n] for n in M.nodes], [M.b[n] for n in M.nodes])]
    link = np.zeros((2 * n_y, n_x + n_y))      # x_a <= cap * y_road
    for r, a in enumerate(both):
        link[r, M.arcs.index(a)] = 1
        link[r, n_x + r % n_y] = -cap
    rows.append(LinearConstraint(link, -np.inf, 0))
    ub = np.r_[[M.cap[a] for a in M.arcs], np.ones(n_y)]
    res = milp(c, constraints=rows, bounds=Bounds(0, ub),
               integrality=np.r_[np.zeros(n_x),
                                 np.full(n_y, 0 if relax else 1)],
               options={"time_limit": time_limit})
    if res.x is None:
        raise RuntimeError(res.message)
    built = {a for i, a in enumerate(cand) if res.x[n_x + i] > 0.5}
    return float(res.fun), built


def new_road_cents(N: RoadNetwork, u: str, v: str, rate: float = 0.08,
           winding: float = 1.05) -> int:
    (x1, y1), (x2, y2) = N.xy[u], N.xy[v]
    km = float(np.hypot(x1 - x2, y1 - y2)) * winding
    return round(100 * rate * km)
