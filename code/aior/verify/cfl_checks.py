"""Independent checks for facility location solutions: feasibility,
optimality by complete enumeration (small instances only), and
detection of big-M values that act as hidden capacities."""
from __future__ import annotations

from itertools import combinations

from scipy.optimize import linprog

from ..data.kestrelwood import FacilityData


def cost(F: FacilityData, open_sites, flows) -> float:
    return sum(F.fixed[f] for f in open_sites) + sum(
        F.cost[k] * q for k, q in flows.items())


def feasibility(F: FacilityData, open_sites, flows,
                tol: float = 1e-6, lot: float = 0.0) -> list[str]:
    bad = []
    for c in F.customers:
        got = sum(flows.get((f, c), 0.0) for f in F.sites)
        if abs(got - F.demand[c]) > tol:
            bad.append(f"{c}: receives {got:.1f} of {F.demand[c]:.0f}")
    for f in F.sites:
        out = sum(flows.get((f, c), 0.0) for c in F.customers)
        limit = F.capacity[f] if f in open_sites else 0.0
        if out > limit + tol:
            bad.append(f"{f}: ships {out:.1f}, limit {limit:.0f}")
    for (f, c), q in flows.items():
        if tol < q < lot - tol:
            bad.append(f"{f}->{c}: {q:.1f} below minimum lot {lot:g}")
    return bad


def transport_cost(F: FacilityData, open_sites) -> float | None:
    """Cheapest way to serve all demand from the given sites (an LP),
    or None if their capacity is insufficient."""
    S, K = list(open_sites), F.customers
    c = [F.cost[f, k] for f in S for k in K]
    A_eq = [[1.0 if k == kk else 0.0 for f in S for k in K]
            for kk in K]
    A_ub = [[1.0 if f == ff else 0.0 for f in S for k in K]
            for ff in S]
    r = linprog(c, A_ub=A_ub, b_ub=[F.capacity[f] for f in S],
                A_eq=A_eq, b_eq=[F.demand[k] for k in K],
                method="highs")
    return r.fun if r.status == 0 else None


def enumerate_optimum(F: FacilityData) -> tuple[float, tuple]:
    """Try every set of open sites. 2^n - 1 LPs: small n only."""
    best: tuple[float, tuple[str, ...]] = (float("inf"), ())
    total = sum(F.demand.values())
    for n in range(1, len(F.sites) + 1):
        for S in combinations(F.sites, n):
            if sum(F.capacity[f] for f in S) < total:
                continue                     # cannot be feasible
            t = transport_cost(F, S)
            if t is not None:
                best = min(best, (sum(F.fixed[f] for f in S) + t, S))
    return best


def binding_big_m(F: FacilityData, flows, big_m,
                  tol: float = 1e-6) -> list[tuple]:
    """Arcs where a flow sits exactly at a big-M that is smaller than
    the arc's natural bound min(d_c, q_f): M is acting as a capacity
    that no requirement states."""
    return [k for k, q in flows.items()
            if abs(q - big_m[k]) <= tol
            and big_m[k] < min(F.demand[k[1]], F.capacity[k[0]]) - tol]
