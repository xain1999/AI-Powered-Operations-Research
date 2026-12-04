"""Chapter 14 debugging clinic: ten broken models, each located by a
diagnostic that does not know where the bug is. Writes clinic.out
(stdout) and tab_clinic.tex."""
import re
from dataclasses import replace

import pyomo.environ as pyo
from clinic_util import plan_of
from pyomo.contrib.appsi.solvers import Highs

from aior import diagnose as dg
from aior.data.kestrelwood import (
    PlantData,
    facility_data,
    machine_shop,
    plant_data,
)
from aior.models import cfl, jobshop
from aior.models import plant_pyomo as pp
from aior.models.solution import PlanSolution
from aior.verify import cfl_checks, plant_checks

D = plant_data()
rows: list[tuple[str, str, str, str]] = []


def case(n: int, bug: str, symptom: str, tool: str, finding: str,
         short: str):
    rows.append((bug, symptom, tool, short))
    print(f"[{n}] {bug}\n    symptom: {symptom}\n    {tool}: {finding}")


# 1. contract minimums entered per month instead of per week
m = pp.build(replace(D, l={k: 4 * v for k, v in D.l.items()}))
rep = dg.solve(m)
found = dg.iis(m)
el = dg.elastic(m)
case(1, "contracts per month, not per week", rep.status, "IIS",
     ", ".join(found), ", ".join(found))
print("    elastic:", ", ".join(f"{k} {v:+.0f}" for k, v in el.items()))

# 2. warehouse space typed as 1.2 m2 instead of 12
m = pp.build(replace(D, W=1.2))
rep = dg.solve(m)
found = dg.iis(m)
el = dg.elastic(m)
nb = sum(f.startswith("bound") for f in found)
case(2, "space 1.2 instead of 12 m2", rep.status, "IIS",
     ", ".join(found), ", ".join(found[:-nb]) + f" + {nb} bounds")
print("    elastic:", ", ".join(f"{k} {v:+.1f}" for k, v in el.items()))

# 3. spot sales priced per carton of 6, entered per unit
m = pp.build(D)
m.z = pyo.Var(m.P, m.T, within=pyo.NonNegativeReals)  # bought [unit]
m.w = pyo.Var(m.P, m.T, within=pyo.NonNegativeReals)  # spot [unit]
for (p, t), con in m.bal.items():
    con.set_value(con.body + m.z[p, t] - m.w[p, t] == con.upper)
buy = {p: 0.9 * D.c[p] for p in m.P}             # USD/unit
spot = {p: 6 * 0.5 * D.c[p] for p in m.P}        # USD/carton, as unit
m.obj.expr = m.obj.expr + sum(spot[p] * m.w[p, t] - buy[p] * m.z[p, t]
                              for p in m.P for t in m.T)
rep = dg.solve(m)
found = dg.unbounded_directions(m)
case(3, "spot price per carton read as per unit", rep.status,
     "artificial bounds", f"{len(found)} at the bound: "
     f"{sum(v[0] == 'w' for v in found)} spot sales w, "
     f"{sum(v[0] == 'z' for v in found)} purchases z",
     f"{len(found)} variables at the bound, all w and z")

# 4. regular capacity exported in minutes instead of hours
tiny = PlantData(weeks=[1], c={"H": 60.0}, h={"H": 1.5}, b={"H": 0.1},
                 a={("m", "H"): 2.0}, u={("m", 1): 100.0},
                 o={"m": 20.0}, k={"m": 45.0}, d={("H", 1): 60},
                 l={("H", 1): 10}, I0={"H": 10}, W=100.0)
good = dg.solve(pp.build(tiny)).objective
bad = dg.solve(pp.build(replace(tiny, u={("m", 1): 6000.0}))).objective
case(4, "capacity in minutes, not hours", "plausible plan",
     "known solution", f"tiny instance {bad:,.1f} USD, "
     f"hand solution {good:,.1f}",
     f"{bad:,.0f} USD, by hand {good:,.0f}")

# 5. sign error in the objective: overtime cost added, not subtracted
m = pp.build(D)
m.obj.expr = m.obj.expr + 2 * sum(D.k[r] * m.v[r, t]
                                  for r in m.R for t in m.T)
rep = dg.solve(m)
plan = plan_of(m, rep)
bad5 = plant_checks.feasibility(D, plan)
true5 = plant_checks.contribution(D, plan)
case(5, "overtime cost added, not subtracted", rep.status,
     "independent check", f"reported {rep.objective:,.0f} USD, "
     f"recomputed {true5:,.0f}",
     f"reported {rep.objective:,.0f}, recomputed {true5:,.0f}")

# 6. end-stock requirement attached to the first week
m = pp.build(D)
for p, con in m.endstock.items():
    con.set_value(m.I[p, m.T.first()] >= D.I0[p])
rep = dg.solve(m)
bad6 = plant_checks.feasibility(D, plan_of(m, rep))
case(6, "end stock required in week 1", rep.status,
     "independent check", f"{len(bad6)} violations, e.g. {bad6[0]}",
     f"{len(bad6)} end-stock violations")

# 7. one demand row missing from the data; the code reads it as 0
d7 = {k: v for k, v in D.d.items() if k != ("F", 4)}
m = pp.build(D)
for (p, t), con in m.ceil.items():
    con.set_value(m.s[p, t] <= d7.get((p, t), 0))
rep = dg.solve(m)
gone = dg.missing_keys(d7, list(D.c), D.weeks)
case(7, "demand row missing, read as zero", rep.status,
     "data completeness", f"missing {gone}, plan sells "
     f"{round(pyo.value(m.s['F', 4]))} F in week 4",
     "missing ({}, {})".format(*gone[0]))

# 8. objective sense left at Pyomo's default (minimize)
m = pp.build(D)
m.obj.sense = pyo.minimize
rep = dg.solve(m)
PT = [(p, t) for p in D.c for t in D.weeks]
simple = PlanSolution("simple", 0.0,                # contracts only
                      {k: float(D.l[k]) for k in PT},
                      {k: float(D.l[k]) for k in PT},
                      {(p, t): float(D.I0[p]) for p, t in PT},
                      {(r, t): 0.0 for r in D.o for t in D.weeks})
simple.objective = plant_checks.contribution(D, simple)
assert not plant_checks.feasibility(D, simple)
case(8, "objective sense left at minimize", rep.status,
     "a feasible plan", f"contracts only earn {simple.objective:,.0f}"
     f" USD, more than the optimum {rep.objective:,.0f}",
     f"{simple.objective:,.0f} > {rep.objective:,.0f} USD")

# 9. a time-limited MILP reported as optimal
res = jobshop.milp(machine_shop(2026, 10, 10), time_limit=10.0)
gap = (res.makespan - res.bound) / res.makespan
case(9, "time limit read as optimal", "a schedule",
     "status and bound", f"{res.status}, makespan {res.makespan:.0f}"
     f", bound {res.bound:.0f} (gap {100 * gap:.0f}%)",
     f"{res.status}, gap {100 * gap:.0f}%")

# 10. 'a safely large M' and presolve off: trickle flow
F = facility_data()
m = cfl.build(F, strong=False)
for f in m.S:
    m.cap[f].set_value(sum(m.x[f, c] for c in m.K) <= F.capacity[f])
m.link = pyo.Constraint(m.S, rule=lambda m, f:
                        sum(m.x[f, c] for c in m.K) <= 1e10 * m.y[f])
opt = Highs()
opt.highs_options = {"presolve": "off"}
r10 = opt.solve(m)
frac = dg.integrality(m)
st = dg.statistics(m)
opened = [f for f in m.S if pyo.value(m.y[f]) > 0.5]
flows = {k: pyo.value(v) for k, v in m.x.items() if pyo.value(v) > 1e-6}
bad10 = cfl_checks.feasibility(F, opened, flows)
true = dg.solve(cfl.build(F)).objective
m.link.deactivate()                     # same model, default presolve
m.link2 = pyo.Constraint(m.S, rule=lambda m, f:
                         sum(m.x[f, c] for c in m.K) <= 1e10 * m.y[f])
default = dg.solve(m).objective
case(10, "M = 1e10, presolve off", r10.termination_condition.name,
     "integrality check", f"{len(frac)} of 8 binaries fractional, "
     f"largest {max(v for _, v in frac):.1e}",
     f"{len(frac)} fractional binaries")
print(f"    reported cost {r10.best_feasible_objective:,.2f}, "
      f"true optimum {true:,.2f}")
print(f"    same model, default presolve: cost {default:,.2f}")
print(f"    coefficient range {st.coef[0]:g} to {st.coef[1]:g}")
print(f"    with y rounded: {len(bad10)} violations, e.g. {bad10[0]}")

def tex(text: str) -> str:
    text = text.replace("_", r"\_").replace("%", r"\%")
    text = text.replace("<", "$<$").replace(">", "$>$")
    text = text.replace(" m2", r" m\textsuperscript{2}")
    return re.sub(r"(?<![\w,])-(\d)", r"$-$\1", text)


with open("ch14/tab_clinic.tex", "w") as fh:
    for i, row in enumerate(rows, 1):
        fh.write(f"{i} & " + " & ".join(tex(c) for c in row)
                 + "\\\\\n")
