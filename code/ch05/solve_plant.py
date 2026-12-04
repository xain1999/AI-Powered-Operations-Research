"""Listing 5.5 -- solve Model 4.1 with two modeling layers and verify
the result independently. Writes the tables printed in Section 5.8.
"""
from pathlib import Path

from aior.data.kestrelwood import plant_data
from aior.models import plant_pulp, plant_pyomo
from aior.verify.plant_checks import dual_certificate, feasibility

D = plant_data()
a = plant_pyomo.solve(D)
b = plant_pulp.solve(D)

print(f"Pyomo+HiGHS: {a.status}, objective {a.objective:,.2f} USD")
print(f"PuLP+HiGHS : {b.status}, objective {b.objective:,.2f} USD")
gap = max(abs(a.x[k] - b.x[k]) for k in a.x)
print(f"largest difference between the two plans: {gap:.2f} units")
print("violations, Pyomo plan:", feasibility(D, a) or "none")
print("violations, PuLP plan :", feasibility(D, b) or "none")
cert = dual_certificate(D, a)
print(f"  primal objective (recomputed): "
      f"{cert['primal_objective']:,.4f}")
print(f"  dual objective              : {cert['dual_objective']:,.4f}")
print(f"  largest dual infeasibility  : "
      f"{cert['max_dual_infeasibility']:.1e}")
print(f"  dual sign errors            : {cert['dual_sign_errors']}")
print(f"  largest complementarity gap : "
      f"{cert['max_complementarity_violation']:.1e}")
pi = [a.duals["cap", ("m", t)] for t in D.weeks]
print("machining shadow price by week [USD/h]:\n   ",
      [round(v, 2) for v in pi])
print("overtime used [h]:", round(sum(a.v.values()), 6))
per_hour = {p: round(D.c[p] / D.a["m", p], 2) for p in D.c}
print("contribution per machining hour [USD/h]:\n   ", per_hour)
print("contract shadow price, housings [USD/unit]:\n   ",
      [round(a.duals["contract", ("H", t)], 2) for t in D.weeks])
print("end-stock shadow prices [USD/unit]:\n   ",
      {p: round(a.duals["endstock", (p,)], 2) for p in D.c})

out = Path(__file__).parent              # tables for the book
names = {"B": "Bracket", "H": "Housing", "F": "Flange",
         "C": "Coupling"}
rows = []
for p in ["B", "H", "F", "C"]:
    cells = [f"{a.x[p, t]:.1f}" for t in D.weeks]
    cells += [f"{a.s[p, t]:.1f}" for t in D.weeks]
    unmet = sum(D.d[p, t] - a.s[p, t] for t in D.weeks)
    rows.append(f"{names[p]} & " + " & ".join(cells)
                + f" & {unmet:.1f} & {a.I[p, D.weeks[-1]]:.1f}\\\\")
(out / "tab_plan.tex").write_text("\n".join(rows) + "\n")
rows = []
for r, label in [("m", "Machining"), ("a", "Assembly"),
                 ("f", "Finishing")]:
    use = [sum(D.a[r, p] * a.x[p, t] for p in D.c) for t in D.weeks]
    cells = [f"{u:.1f}/{D.u[r, t]:g}" for u, t in zip(use, D.weeks)]
    cells += [f"{a.duals['cap', (r, t)]:.2f}" for t in D.weeks]
    rows.append(f"{label} & " + " & ".join(cells) + "\\\\")
(out / "tab_resources.tex").write_text("\n".join(rows) + "\n")
