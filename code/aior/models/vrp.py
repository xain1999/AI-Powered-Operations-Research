"""Vehicle routing (Chapter 19): instances, an exact MILP for the
capacitated problem, and OR-Tools Routing for time windows."""
from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import networkx as nx
import pyomo.environ as pyo

from .. import diagnose as dg


@dataclass(frozen=True)
class Instance:
    name: str
    xy: list[tuple[float, float]]       # node 0 is the depot
    demand: list[float]
    capacity: float
    vehicles: int
    ready: list[float] | None = None    # time windows, or None
    due: list[float] | None = None
    service: float = 0.0
    rounding: str = "nint"    # "nint" (TSPLIB), "trunc1" or "exact"
    minutes: float = 1.0                # travel time per unit distance

    @property
    def n(self) -> int:
        return len(self.xy)

    def dist(self, i: int, j: int) -> float:
        d = math.dist(self.xy[i], self.xy[j])
        if self.rounding == "nint":
            return float(math.floor(d + 0.5))
        if self.rounding == "trunc1":     # exact-method VRPTW papers
            return math.floor(10 * d) / 10
        return d

    def travel(self, i: int, j: int) -> float:
        """Time from the start of service at i to arrival at j."""
        return (self.service if i != 0 else 0.0) \
            + self.minutes * self.dist(i, j)


def read(path: str | Path, rounding: str = "nint",
         vehicles: int | None = None) -> Instance:
    """Read a CVRP or CVRPTW file in VRPLIB format (data only)."""
    head: dict[str, str] = {}
    sec: dict[str, list[list[float]]] = {}
    current = None
    for line in Path(path).read_text().splitlines():
        s = line.strip()
        if not s or s == "EOF":
            continue
        if s.endswith("SECTION"):
            current = s
            sec[current] = []
        elif ":" in s and current is None:
            k, v = s.split(":", 1)
            head[k.strip()] = v.strip()
        elif current is not None:
            sec[current].append([float(t) for t in s.split()])
    xy = [(r[1], r[2]) for r in sec["NODE_COORD_SECTION"]]
    dem = [r[1] for r in sec["DEMAND_SECTION"]]
    tw = sec.get("TIME_WINDOW_SECTION")
    fleet = vehicles or int(head.get("VEHICLES", len(xy)))
    return Instance(head["NAME"], xy, dem, float(head["CAPACITY"]),
                    fleet,
                    [r[1] for r in tw] if tw else None,
                    [r[2] for r in tw] if tw else None,
                    float(head.get("SERVICE_TIME", 0)), rounding)


def cvrp_exact(I: Instance, time_limit: float = 600.0,
               max_rounds: int = 200) -> dict:
    """Two-index vehicle-flow MILP with rounded capacity cuts
    x(delta(S)) >= 2 ceil(d(S)/Q), added for the customer sets that
    form a component of the current solution and violate them."""
    V, C = range(I.n), range(1, I.n)
    E = [(i, j) for i in V for j in V if i < j]
    m = pyo.ConcreteModel()
    m.x = pyo.Var(E, within=pyo.NonNegativeIntegers,
                  bounds=lambda m, i, j: (0, 2 if i == 0 else 1))
    m.obj = pyo.Objective(expr=sum(I.dist(i, j) * m.x[i, j]
                                   for i, j in E))
    m.deg = pyo.Constraint(C, rule=lambda m, c: sum(
        m.x[e] for e in E if c in e) == 2)
    m.cuts = pyo.ConstraintList()
    rounds = 0
    while True:
        rep = dg.solve(m, time_limit=time_limit)
        if not rep.optimal:
            break
        G = nx.Graph([e for e in E if pyo.value(m.x[e]) > 0.5
                      and 0 not in e])
        G.add_nodes_from(C)
        added = 0
        for S in nx.connected_components(G):
            need = 2 * math.ceil(sum(I.demand[c] for c in S)
                                 / I.capacity)
            cut = [e for e in E if (e[0] in S) != (e[1] in S)]
            if sum(pyo.value(m.x[e]) for e in cut) < need - 1e-6:
                m.cuts.add(sum(m.x[e] for e in cut) >= need)
                added += 1
        rounds += 1
        if added == 0 or rounds >= max_rounds:
            break
    routes = _routes(I, {e: round(pyo.value(m.x[e])) for e in E})
    return {"status": rep.status, "cost": rep.objective,
            "bound": rep.bound, "rounds": rounds,
            "cuts": len(m.cuts), "routes": routes}


def _routes(I: Instance, x: dict) -> list[list[int]]:
    adj: dict[int, list[int]] = {i: [] for i in range(I.n)}
    for (i, j), v in x.items():
        for _ in range(v):
            adj[i].append(j)
            adj[j].append(i)
    routes, used = [], set()
    for start in list(adj[0]):
        if start in used:
            continue
        route, prev, cur = [], 0, start
        while cur != 0:
            route.append(cur)
            used.add(cur)
            nxt = [v for v in adj[cur] if v != prev] or [0]
            prev, cur = cur, nxt[0]
        routes.append(route)
    return routes


def ortools_vrptw(I: Instance, seconds: float = 30.0, scale: int = 100,
                  travel: Callable[[int, int], float] | None = None,
                  solutions: int | None = None) -> dict:
    """OR-Tools Routing with guided local search. Costs are scaled to
    integers; travel times are rounded up, so a route that OR-Tools
    accepts is also feasible in exact arithmetic. With `solutions`,
    the search also stops after that many solutions, which, unlike a
    time limit, gives the same routes on every run and machine."""
    from ortools.constraint_solver import pywrapcp, routing_enums_pb2
    tt = travel or I.travel
    mgr = pywrapcp.RoutingIndexManager(I.n, I.vehicles, 0)
    rt = pywrapcp.RoutingModel(mgr)
    cost = [[round(scale * I.dist(i, j)) for j in range(I.n)]
            for i in range(I.n)]
    time = [[math.ceil(scale * tt(i, j) - 1e-9) for j in range(I.n)]
            for i in range(I.n)]
    node = mgr.IndexToNode
    arc = rt.RegisterTransitCallback(
        lambda a, b: cost[node(a)][node(b)])
    rt.SetArcCostEvaluatorOfAllVehicles(arc)
    load = rt.RegisterUnaryTransitCallback(
        lambda a: int(I.demand[node(a)]))
    rt.AddDimensionWithVehicleCapacity(load, 0, [int(I.capacity)]
                                       * I.vehicles, True, "Load")
    if I.ready is not None and I.due is not None:
        horizon = int(scale * I.due[0])
        step = rt.RegisterTransitCallback(
            lambda a, b: time[node(a)][node(b)])
        rt.AddDimension(step, horizon, horizon, False, "Time")
        dim = rt.GetDimensionOrDie("Time")
        for c in range(1, I.n):
            dim.CumulVar(mgr.NodeToIndex(c)).SetRange(
                math.ceil(scale * I.ready[c]),
                math.floor(scale * I.due[c]))
        for v in range(I.vehicles):
            for idx in (rt.Start(v), rt.End(v)):
                dim.CumulVar(idx).SetRange(int(scale * I.ready[0]),
                                           horizon)
    p = pywrapcp.DefaultRoutingSearchParameters()
    p.first_solution_strategy = (
        routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC)
    p.local_search_metaheuristic = (
        routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH)
    p.time_limit.FromMilliseconds(int(1000 * seconds))
    if solutions is not None:          # a deterministic stopping rule
        p.solution_limit = solutions
    sol = rt.SolveWithParameters(p)
    if sol is None:
        return {"status": "no solution", "routes": []}
    routes = []
    for v in range(I.vehicles):
        idx, r = sol.Value(rt.NextVar(rt.Start(v))), []
        while not rt.IsEnd(idx):
            r.append(node(idx))
            idx = sol.Value(rt.NextVar(idx))
        if r:
            routes.append(r)
    return {"status": "solution", "routes": routes,
            "reported": sol.ObjectiveValue() / scale}
