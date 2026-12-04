"""Listing 2.2 -- three ways AI-written solver code goes wrong,
run against the installed SciPy. Model 1.1: max 40x_B + 60x_H."""
import warnings

import scipy
from scipy.optimize import linprog

c = [40.0, 60.0]                          # contribution, USD/unit
A = [[1, 2], [1, 1], [0, 1], [1, 0]]
b = [100, 80, 30, 50]
print(f"SciPy {scipy.__version__}")

# (a) Invented keyword: linprog has no `maximize` argument.
try:
    linprog(c, A_ub=A, b_ub=b, maximize=True)
except TypeError as err:
    print("(a) loud failure:\n   ", err)

# (b) Forgotten sign change: linprog minimizes, so passing +c
#     minimizes contribution. Nothing fails; the answer is wrong.
r = linprog(c, A_ub=A, b_ub=b, method="highs")
status = r.message.split("(")[-1].rstrip(")")
print(f"(b) silent failure: {status}\n    x={r.x.round(1).tolist()},"
      f" objective={r.fun:.0f}")

# (c) Out-of-date method name: still runs, but with a warning that
#     is easy to miss outside a test run.
with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter("always")
    r = linprog([-v for v in c], A_ub=A, b_ub=b, method="simplex")
print(f"(c) runs with warning: x={r.x.round(1).tolist()};",
      caught[0].category.__name__ if caught else "no warning")
