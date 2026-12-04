"""Chapter 19: Solomon's RC208 with OR-Tools, and gaps reported
against the reference solution under one distance convention."""
from pathlib import Path

from aior.models import vrp
from aior.verify import route_checks as rc

FILE = "data/benchmarks/RC208.vrp"
ref = [[int(x) for x in line.split(":")[1].split()]
       for line in Path("data/benchmarks/RC208.sol").read_text()
       .splitlines() if line.startswith("Route")]
I = vrp.read(FILE, rounding="exact")
print(f"{I.name}: {I.n - 1} customers, {I.vehicles} vehicles, "
      f"capacity {I.capacity:g}, service {I.service:g}")
print(f"reference solution: {len(ref)} routes, checker "
      f"{rc.check(I, ref) or 'no violations'}")
for conv in ("trunc1", "exact"):
    J = vrp.read(FILE, rounding=conv)
    print(f"  length with {conv:6s} distances: {rc.length(J, ref):.2f}")
best = rc.length(I, ref)
rows = []
for sec in (5, 30, 120):
    o = vrp.ortools_vrptw(I, seconds=sec)
    L = rc.length(I, o["routes"])
    bad = rc.check(I, o["routes"])
    gap = 100 * (L - best) / best
    rows.append((sec, len(o["routes"]), L, gap, len(bad)))
    print(f"OR-Tools {sec:3d} s: {len(o['routes'])} routes, length "
          f"{L:.2f}, gap to reference {gap:+.2f}%, checker "
          f"{len(bad)} violations")
with open("ch19/tab_rc208.tex", "w") as fh:
    fh.write(f"reference & {len(ref)} & {best:.2f} & -- & 0\\\\\n")
    for sec, k, L, gap, nbad in rows:
        fh.write(f"OR-Tools, {sec} s & {k} & {L:.2f} & {gap:+.2f} & "
                 f"{nbad}\\\\\n")
