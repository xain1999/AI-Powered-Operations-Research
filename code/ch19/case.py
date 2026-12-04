"""Chapter 19 case: van deliveries from DC D4 with time windows.
OR-Tools routes, checked; a lower bound from the capacitated problem
without time windows; and what-if variations. Writes case.out
(stdout), tab_case.tex and map data."""
from dataclasses import replace

from aior.data.kestrelwood import delivery_tw
from aior.models import vrp
from aior.verify import route_checks as rc

I = delivery_tw()
SECONDS = 30


def run(J: vrp.Instance) -> tuple[float, list[list[int]], list[str]]:
    o = vrp.ortools_vrptw(J, seconds=SECONDS)
    return rc.length(J, o["routes"]), o["routes"], rc.check(J,
                                                           o["routes"])


L, routes, bad = run(I)
print(f"{I.n - 1} customers, {sum(I.demand):.0f} pallets, vans of "
      f"{I.capacity:.0f} pallets")
print(f"OR-Tools ({SECONDS} s): {len(routes)} routes, {L:.1f} km, "
      f"checker {len(bad)} violations")
for k, r in enumerate(routes, 1):
    t, prev = 0.0, 0
    for c in [*r, 0]:
        t = max(t + I.minutes * I.dist(prev, c), I.ready[c])  # type: ignore
        t += I.service if c else 0.0
        prev = c
    print(f"  route {k}: {len(r):2d} stops, "
          f"{sum(I.demand[c] for c in r):2.0f} pallets, back at "
          f"{7 + int(t // 60):02d}:{int(t % 60):02d}")
lb = vrp.cvrp_exact(replace(I, ready=None, due=None), time_limit=30,
                    max_rounds=20)
print(f"lower bound (no time windows, {lb['rounds']} cut rounds): "
      f"{lb['bound']:.1f} km; gap at most "
      f"{100 * (L - lb['bound']) / L:.1f}%")

SCEN = [("as planned", I),
        ("all windows all day", replace(
            I, ready=[0.0] * I.n, due=[600.0] * I.n)),
        ("vans of 14 pallets", replace(I, capacity=14.0)),
        ("stops of 10 minutes", replace(I, service=10.0))]
with open("ch19/tab_case.tex", "w") as fh:
    for name, J in SCEN:
        Lj, rj, bj = (L, routes, bad) if J is I else run(J)
        print(f"{name}: {len(rj)} routes, {Lj:.1f} km "
              f"({Lj - L:+.1f}), checker {len(bj)} violations")
        fh.write(f"{name} & {len(rj)} & {Lj:.1f} & {Lj - L:+.1f} & "
                 f"{len(bj)}\\\\\n")

with open("ch19/routes.dat", "w") as fh:
    for r in routes:
        for c in [0, *r, 0]:
            fh.write(f"{I.xy[c][0]} {I.xy[c][1]}\n")
        fh.write("\n")
files = {k: open(f"ch19/stops_{k}.dat", "w")
         for k in ("morning", "afternoon", "allday")}
for c in range(1, I.n):
    slot = ("morning" if I.due[c] <= 240  # type: ignore[index]
            else "afternoon" if I.ready[c] >= 240  # type: ignore
            else "allday")
    files[slot].write(f"{I.xy[c][0]} {I.xy[c][1]}\n")
for fh in files.values():
    fh.close()
