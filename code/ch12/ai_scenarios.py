"""Section 12.6 -- demand scenarios written by an assistant, checked
against the agreed demand model, and the plan they lead to evaluated
on the same 10,000 test scenarios as Table 12.1."""
import numpy as np

from aior.data.kestrelwood import capacity_data, demand_scenarios
from aior.models import capacity as cp

AI = np.array([          # [AI exhibit - constructed]  B, H, F, C
    [3100, 1800, 2700, 1600], [2900, 1750, 2600, 1550],
    [3200, 1900, 2750, 1650], [3000, 1850, 2650, 1600],
    [3300, 1950, 2800, 1700], [2800, 1700, 2500, 1500],
    [3050, 1800, 2650, 1600], [3150, 1850, 2700, 1650],
    [61, 36, 53, 32], [2950, 1750, 2600, 1550],
    [3250, 1900, 2800, 1700], [2850, 1700, 2550, 1500]], float)

C = capacity_data()
ref = demand_scenarios(C, 200, seed=1)
test = demand_scenarios(C, 10_000, seed=999)


def report(name, X):
    cv = X.std(0, ddof=1) / X.mean(0)
    r = np.corrcoef(np.log(X).T)[np.triu_indices(4, 1)]
    print(f"{name:20} mean B {X[:, 0].mean():6,.0f}  CV {cv.min():.2f}-"
          f"{cv.max():.2f}  corr of logs {r.min():.2f}-{r.max():.2f}")


report("agreed model (200)", ref)
report("assistant (12)", AI)
med = np.median(AI, axis=0)
bad = np.flatnonzero((AI < 0.2 * med).any(axis=1))
print("rows below 20% of the median:", (bad + 1).tolist(),
      "->", AI[bad].astype(int).tolist())
clean = np.delete(AI, bad, axis=0)
report("assistant, cleaned", clean)

for name, X in (("assistant (12)", AI), ("assistant, cleaned", clean),
                ("agreed model (200)", ref)):
    K = cp.saa(C, X)[0]
    p, fill = cp.evaluate(C, K, test, fill=True)
    print(f"plan from {name:19} K_m {K['m']:6,.0f}  E[profit] "
          f"{p.mean():8,.0f}  5% {np.quantile(p, 0.05):7,.0f}  "
          f"P(all served) {np.mean(fill > 1 - 1e-9):4.1%}")
