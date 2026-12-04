"""Chapter 18: solve the network plan, check it, report its costs and
flows, and re-solve it under what-if scenarios. Writes plan.out
(stdout), tab_costs.tex, tab_scen.tex and the map data."""
import math
from dataclasses import replace

from aior import diagnose as dg
from aior.data.kestrelwood import SupplyData, supply_network
from aior.models import supply
from aior.verify import supply_checks as sc

S = supply_network()


def run(D: SupplyData, integer: bool = True):
    m = supply.build(D, integer_trucks=integer)
    rep = dg.solve(m, time_limit=300, mip_gap=1e-6)
    plan = supply.plan_of(m)
    return rep, plan, sc.feasibility(D, plan)


rep, plan, bad = run(S)
lp, _, _ = run(S, integer=False)
level = sc.stock(S, plan)
parts = {
    "production": sum(S.prod_cost[f, k] * v
                      for (f, k, _), v in plan.p.items()),
    "trucks plant to DC": sum(S.truck_cost[k, j] * v
                              for (k, j, _), v in plan.n.items()),
    "pallet freight DC to region": sum(S.out_cost[j, r] * v
                                       for (_, j, r, _), v
                                       in plan.y.items()),
    "holding at DCs": sum(S.hold[f] * v
                          for (f, _, _), v in level.items())}
total = sc.cost(S, plan)
print(f"status {rep.status}, cost {rep.objective:,.2f} USD, "
      f"gap {100 * (rep.gap or 0):.4f}%, checker: {len(bad)} "
      f"violations, recomputed {total:,.2f}")
print(f"LP relaxation (fractional trucks): {lp.objective:,.2f} USD")
# the LP plan with its trucks rounded up is a feasible plan
_, lp_plan, _ = run(S, integer=False)
rounded = replace(lp_plan, n={
    (k, j, t): float(math.ceil(sum(lp_plan.q[f, k, j, t]
                                   for f in S.families)
                               / S.truck_cap - 1e-9))
    for (k, j, t) in lp_plan.n})
print(f"LP plan, trucks rounded up: {sc.cost(S, rounded):,.2f} USD, "
      f"checker {len(sc.feasibility(S, rounded))} violations")
trucks = sum(plan.n.values())
sent = sum(plan.q.values())
print(f"{trucks:.0f} trucks carry {sent:,.0f} pallets: "
      f"{sent / trucks / S.truck_cap:.1%} of capacity")
for k in S.plants:
    made = [sum(plan.p[f, k, t] for f in S.families) for t in S.weeks]
    print(f"plant {k}: {sum(made):,.0f} pallets, full in "
          f"{sum(x >= S.prod_cap[k] - 1e-6 for x in made)} of "
          f"{len(S.weeks)} weeks")
for j in S.dcs:
    out = [sum(plan.y[f, j, r, t] for f in S.families
               for r in S.regions) for t in S.weeks]
    full = sum(x >= S.throughput[j] - 1e-6 for x in out)
    print(f"{j}: {sum(out):,.0f} pallets out, weeks at the "
          f"throughput limit: {full} of {len(S.weeks)}")
with open("ch18/tab_costs.tex", "w") as fh:
    for name, v in parts.items():
        fh.write(f"{name} & {v:,.0f} & {100 * v / total:.1f}\\\\\n")
    fh.write(f"\\midrule\ntotal & {total:,.0f} & 100.0\\\\\n")

# map: plant-to-DC lanes used, and each region's main DC
with open("ch18/lanes.dat", "w") as fh:
    for k in S.plants:
        for j in S.dcs:
            if sum(plan.n[k, j, t] for t in S.weeks) > 0.5:
                fh.write(f"{S.xy[k][0]} {S.xy[k][1]}\n"
                         f"{S.xy[j][0]} {S.xy[j][1]}\n\n")
with open("ch18/serve.dat", "w") as fh:
    for r in S.regions:
        vol = {j: sum(plan.y[f, j, r, t] for f in S.families
                      for t in S.weeks) for j in S.dcs}
        j = max(vol, key=vol.__getitem__)
        fh.write(f"{S.xy[j][0]} {S.xy[j][1]}\n"
                 f"{S.xy[r][0]} {S.xy[r][1]}\n\n")
for name, keys in (("plants", S.plants), ("dcs", S.dcs),
                   ("regions", S.regions)):
    with open(f"ch18/{name}.dat", "w") as fh:
        fh.write("x y label\n")
        for k in keys:
            fh.write(f"{S.xy[k][0]} {S.xy[k][1]} {k}\n")

# what-if scenarios
base = rep.objective


def scaled(D: SupplyData, f: float) -> SupplyData:
    return replace(D, demand={k: round(v * f)
                              for k, v in D.demand.items()})


SCEN = [
    ("demand +10%", scaled(S, 1.1)),
    ("truck cost +25%", replace(S, truck_cost={
        k: 1.25 * v for k, v in S.truck_cost.items()})),
    ("D4 throughput +20 pallets/week", replace(S, throughput={
        **S.throughput, "D4": S.throughput["D4"] + 20})),
    ("D4 throughput -20 pallets/week", replace(S, throughput={
        **S.throughput, "D4": S.throughput["D4"] - 20})),
    ("safety stock doubled", replace(S, safety={
        k: 2 * v for k, v in S.safety.items()})),
    ("plant K2 capacity -25%", replace(S, prod_cap={
        **S.prod_cap, "K2": 0.75 * S.prod_cap["K2"]})),
]
print("scenario: cost, change, trucks, checker")
with open("ch18/tab_scen.tex", "w") as fh:
    for name, D in SCEN:
        r, pl, bd = run(D)
        if r.objective is None:
            print(f"  {name}: {r.status}")
            fh.write(f"{name} & {r.status} & & & \\\\\n")
            continue
        n = sum(pl.n.values())
        diff = round(r.objective - base, 2) + 0.0
        print(f"  {name}: {r.objective:,.2f} ({diff:+,.2f}), "
              f"{n:.0f} trucks, gap {100 * (r.gap or 0):.4f}%, "
              f"{len(bd)} violations")
        pct = round(100 * diff / base, 2) + 0.0
        label = name.replace("%", r"\%")
        fh.write(f"{label} & {r.objective:,.0f} & {diff:+,.0f} & "
                 f"{pct:+.2f} & {n:.0f}\\\\\n")
