"""Solver-free checks for network flows (Chapter 10)."""
from __future__ import annotations

from itertools import pairwise

import networkx as nx

from ..data.kestrelwood import RoadNetwork

Arc = tuple[str, str]


def check(N: RoadNetwork, flow: dict[Arc, float],
          tol: float = 1e-6) -> list[str]:
    """Bounds on every arc; outflow - inflow = b at every node. Arcs
    missing from `flow` carry zero; flow on a non-arc is an error."""
    bad = [f"arc {a}: not in the network" for a in flow
           if a not in N.cap]
    if bad:
        return bad
    bad = [f"arc {a}: flow {x:g} outside [0, {N.cap[a]}]"
           for a, x in flow.items() if x < -tol or x > N.cap[a] + tol]
    net = dict.fromkeys(N.nodes, 0.0)
    for (u, v), x in flow.items():
        net[u] += x
        net[v] -= x
    bad += [f"node {n}: outflow - inflow = {net[n]:g}, b = {N.b[n]}"
            for n in N.nodes if abs(net[n] - N.b[n]) > tol]
    return bad


def cost(N: RoadNetwork, flow: dict[Arc, float]) -> float:
    return sum(N.cost[a] * x for a, x in flow.items()) / 100


def negative_cycle(N: RoadNetwork, flow: dict[Arc, float],
                   tol: float = 1e-6) -> tuple[list[str], int] | None:
    """Optimality certificate for a single-commodity flow. A feasible
    flow has minimum cost if and only if its residual network, built
    over every arc of N, has no negative-cost cycle. Returns
    such a cycle with its cost in cents per unit, or None if there is
    none (the flow is optimal)."""
    R = nx.DiGraph()
    for u, v in N.cap:                       # every arc, used or not
        x = flow.get((u, v), 0.0)
        c = N.cost[u, v]                     # integer cents
        if x < N.cap[u, v] - tol:            # can still push u -> v
            _add(R, u, v, c)
        if x > tol:                          # can push back v -> u
            _add(R, v, u, -c)
    for n in N.nodes:                        # reach every cycle
        R.add_edge("_root", n, weight=0)
    try:
        cyc = nx.find_negative_cycle(R, "_root")
    except nx.NetworkXError:
        return None
    return cyc, sum(R[u][v]["weight"] for u, v in pairwise(cyc))


def _add(R: nx.DiGraph, u: str, v: str, c: int) -> None:
    if not R.has_edge(u, v) or R[u][v]["weight"] > c:
        R.add_edge(u, v, weight=c)
