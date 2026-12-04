"""Faulty Draft 14.1: an AI-proposed 'fix' for the infeasible plan of
clinic case 2 (space typed as 1.2 m2) that deletes the end-stock
requirement. The fix is judged against the true requirements."""
from dataclasses import replace

from clinic_util import plan_of

from aior import diagnose as dg
from aior.data.kestrelwood import plant_data
from aior.models import plant_pyomo as pp
from aior.verify import plant_checks

D = plant_data()                       # the true data: W = 12 m2
typo = replace(D, W=1.2)

# [AI exhibit - constructed] "Remove the end-stock constraint."
m = pp.build(typo)
m.endstock.deactivate()
rep = dg.solve(m)
plan = plan_of(m, rep)
print(f"'fixed' model: {rep.status}, contribution {rep.objective:,.2f}")
for msg in plant_checks.feasibility(D, plan):
    print("  violates:", msg)
peak = max(sum(D.b[p] * plan.I[p, t] for p in D.c) for t in D.weeks)
print(f"  peak space used {peak:.2f} of {D.W:.0f} m2")

# the real fix: correct the data
m = pp.build(D)
rep = dg.solve(m)
plan = plan_of(m, rep)
print(f"corrected data: {rep.status}, contribution {rep.objective:,.2f}"
      f", violations {len(plant_checks.feasibility(D, plan))}")
