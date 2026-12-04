"""Listing 5.3 -- Faulty Draft 5.1 run for real. The drafted stock
balance forgets the starting stock in week 1. The solver reports an
optimal plan; the independent check shows why it is wrong."""
import pyomo.environ as pyo

from aior.data.kestrelwood import plant_data
from aior.models import plant_pyomo
from aior.verify.plant_checks import feasibility

D = plant_data()
m = plant_pyomo.build(D)
m.del_component(m.bal)


def faulty_balance(m, p, t):                  # as drafted
    if t == 1:
        return m.x[p, t] - m.s[p, t] == m.I[p, t]
    return m.I[p, t - 1] + m.x[p, t] - m.s[p, t] == m.I[p, t]


m.bal = pyo.Constraint(m.P, m.T, rule=faulty_balance)
bad = plant_pyomo.solve(D, model=m)
good = plant_pyomo.solve(D)
print(f"faulty model: {bad.status}, objective {bad.objective:,.2f}")
print(f"correct model: {good.status}, objective {good.objective:,.2f}")
problems = feasibility(D, bad)
print(f"independent check: {len(problems)} violations, e.g.")
for line in problems[:3]:
    print("  -", line)
