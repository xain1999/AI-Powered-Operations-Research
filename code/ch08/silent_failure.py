"""Section 8.6 -- what PuLP 4 reports for an infeasible model, and
what the two Plant 1 implementations do with such an instance."""
from dataclasses import replace

import pulp

from aior.data.kestrelwood import plant_data
from aior.models import plant_pulp, plant_pyomo

prob = pulp.LpProblem("infeasible", pulp.LpMaximize)
x = prob.add_variable("x", lowBound=0)
prob += x
prob += x <= -1                        # no x >= 0 satisfies this
stats = prob.solve(pulp.HiGHS(msg=False))
print(f"status {stats.status_str}, has_solution {stats.has_solution}")
print(f"pulp.value(objective) = {pulp.value(prob.objective)}, "
      f"x = {x.value()}")

D = replace(plant_data(), W=1.0)       # end stock needs 3.2 m2
for layer in (plant_pulp, plant_pyomo):
    try:
        layer.solve(D)
        print(layer.__name__, "returned a plan")
    except RuntimeError as err:
        print(layer.__name__.split(".")[-1], "raised:",
              str(err).split(".")[0])
