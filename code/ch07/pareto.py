"""Listing 7.4 -- cost-emissions frontier by epsilon-constraint and
by weighted sums; writes data for Figure 7.2 and Table 7.2."""
from pathlib import Path

import numpy as np

from aior.data.kestrelwood import facility_data, facility_emissions
from aior.models import biobjective as bo

F = facility_data()
g, e = facility_emissions(F)
c0 = bo.extreme(F, g, e, "cost")
e0 = bo.extreme(F, g, e, "emissions")
caps = list(np.linspace(e0[1], c0[1], 25))
P = bo.nondominated(bo.epsilon_constraint(F, g, e, caps) + [c0, e0])
prices = [0.0] + list(np.geomspace(10, 2e5, 40))
W = bo.nondominated(bo.weighted_sum(F, g, e, prices))
print(f"epsilon-constraint ({len(caps)} caps): {len(P)} Pareto points")
print(f"weighted sum ({len(prices)} prices): {len(W)} Pareto points")
print("w = carbon prices (USD/t) at which each point is optimal")

out, rows = Path(__file__).parent, []
found = {(round(w[0], 2), round(w[1], 4)) for w in W}
for cost, emis, sites in P:
    iv = bo.price_interval((cost, emis), P)
    hit = (round(cost, 2), round(emis, 4)) in found
    price = "unsupported" if iv is None else (
        f"{iv[0]:,.0f} to " + ("any" if iv[1] == float("inf")
                               else f"{iv[1]:,.0f}"))
    print(f"{cost:10,.0f} USD {emis:6.1f} t {len(sites)} sites "
          f"w {price:16} {'found' if hit else 'MISSED'}")
    rows.append(f"{cost:,.0f} & {emis:.1f} & {', '.join(sites)} & "
                f"{price} & {'yes' if hit else 'no'}\\\\")
(out / "tab_pareto.tex").write_text("\n".join(rows) + "\n")

# The price intervals above compare the sampled points only. A point
# is proved supported if, at a price inside its interval, no feasible
# plan has a lower weighted value: the solver's bound shows it.
print("check against all feasible plans (solver bound at mid-price):")
for cost, emis, _ in P:
    iv = bo.price_interval((cost, emis), P)
    if iv is None:
        continue
    w = (iv[0] + iv[1]) / 2 if iv[1] != float("inf") else 2 * iv[0]
    lb = bo.weighted_bound(F, g, e, w)
    val = cost + w * emis
    ok = lb >= val - 1e-4 * abs(val)
    print(f"  {cost:10,.0f} USD  w {w:8,.0f}  gap to bound "
          f"{max(0.0, val - lb) / val:.1e}  "
          f"{'supported' if ok else 'NOT PROVED'}")
for name, pts in [("pareto_eps.dat", P), ("pareto_ws.dat", W)]:
    with open(out / name, "w") as fh:
        fh.write("cost emis\n")
        for p in pts:
            fh.write(f"{p[0] / 1e6:.6f} {p[1]:.4f}\n")
