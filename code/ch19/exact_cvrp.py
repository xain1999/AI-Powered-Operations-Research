"""Chapter 19: E-n22-k4 solved to proven optimality with the
two-index MILP and rounded capacity cuts, and by OR-Tools."""
from dataclasses import replace

from aior.models import vrp
from aior.verify import route_checks as rc

I = vrp.read("data/benchmarks/E-n22-k4.txt")      # TSPLIB rounding
r = vrp.cvrp_exact(I)
print(f"{I.name}: {I.n - 1} customers, capacity {I.capacity:g}")
print(f"MILP with capacity cuts: {r['status']}, cost "
      f"{r['cost']:.0f}, after {r['rounds']} rounds and {r['cuts']} "
      "cuts")
print(f"  checker: {rc.check(I, r['routes']) or 'no violations'}, "
      f"length {rc.length(I, r['routes']):.0f}, "
      f"{len(r['routes'])} routes")
for k, route in enumerate(r["routes"], 1):
    load = sum(I.demand[c] for c in route)
    print(f"  route {k}: {route}, load {load:g}")
o = vrp.ortools_vrptw(replace(I, vehicles=4), seconds=10)
print(f"OR-Tools (10 s): length {rc.length(I, o['routes']):.0f}, "
      f"checker {rc.check(I, o['routes']) or 'no violations'}")
