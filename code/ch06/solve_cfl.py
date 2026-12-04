"""Listing 6.2 -- solve Model 6.1, then verify the result by complete
enumeration and an independent feasibility check. Writes the data for
Figure 6.1."""
from pathlib import Path

from aior.data.kestrelwood import facility_data
from aior.models import cfl
from aior.verify import cfl_checks as cc

F = facility_data()                    # 8 sites, 40 customers
print(f"total demand {sum(F.demand.values()):,.0f} unit/year, "
      f"capacity {sum(F.capacity.values()):,.0f}")
for strong in (False, True):
    name = "strong" if strong else "weak"
    lp = cfl.solve(cfl.build(F, strong, relax=True))
    r = cfl.solve(cfl.build(F, strong))
    print(f"{name:6}: LP bound {lp.objective:11,.2f}  MILP "
          f"{r.objective:11,.2f}  nodes {r.nodes}")
print("open sites:", r.open_sites)

best, sites = cc.enumerate_optimum(F)
print(f"enumeration of {2 ** len(F.sites) - 1} site sets: "
      f"{best:,.2f} with {list(sites)}")
print("feasibility violations:",
      cc.feasibility(F, r.open_sites, r.flows) or "none")

out = Path(__file__).parent            # data for the map figure
with open(out / "sites.dat", "w") as fh:
    fh.write("x y open\n")
    for f in F.sites:
        is_open = int(f in r.open_sites)
        fh.write(f"{F.xy[f][0]} {F.xy[f][1]} {is_open}\n")
with open(out / "arcs.dat", "w") as fh:
    fh.write("x y\n")
    for (f, c), _q in r.flows.items():
        fh.write(f"{F.xy[f][0]} {F.xy[f][1]}\n"
                 f"{F.xy[c][0]} {F.xy[c][1]}\n\n")
with open(out / "customers.dat", "w") as fh:
    fh.write("x y\n")
    for c in F.customers:
        fh.write(f"{F.xy[c][0]} {F.xy[c][1]}\n")
