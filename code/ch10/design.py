"""Section 10.5 -- which candidate roads should be built? The MILP,
its LP relaxation, and a check by enumerating every subset of the
candidates, each solved exactly by network simplex."""
from dataclasses import replace
from itertools import combinations

from aior.data.kestrelwood import road_candidates, road_network
from aior.models import netflow

N = road_network()
cand, fixed = road_candidates(N)
CAP = 2500                                   # units/year, each way
base = netflow.network_simplex(N).cost
z, built = netflow.design(N, cand, fixed, CAP)
z_lp, _ = netflow.design(N, cand, fixed, CAP, relax=True)


def total(roads) -> float:
    """Fixed cost of the roads plus the optimal flow cost with them."""
    both = list(roads) + [(v, u) for u, v in roads]
    cost = dict(N.cost)
    for u, v in roads:
        cost[u, v] = cost[v, u] = netflow.new_road_cents(N, u, v)
    M = replace(N, arcs=N.arcs + both, cost=cost,
                cap=N.cap | dict.fromkeys(both, CAP))
    return netflow.network_simplex(M).cost + sum(fixed[a]
                                                 for a in roads)


def names(roads) -> str:
    return ", ".join(f"{u}-{v}" for u, v in sorted(roads))


subsets = [s for k in range(len(cand) + 1)
           for s in combinations(cand, k)]
best = min(subsets, key=total)
print(f"no new road: {base:,.2f} USD/year")
print(f"MILP: {z:,.2f}  build {names(built)}")
print(f"LP relaxation bound: {z_lp:,.2f}  "
      f"(gap {(z - z_lp) / z:.2%})")
print(f"enumeration of {len(subsets)} subsets: best {total(best):,.2f}"
      f"  build {names(best)}")
for a in sorted(built):
    print(f"{a[0]}-{a[1]} alone saves {base - total([a]):,.2f} "
          f"after its fixed cost of {fixed[a]:,.0f}")
print(f"together they save {base - z:,.2f}")
