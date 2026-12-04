"""Listing 1.1 -- a solver certifies the model, not the business.

Kestrelwood weekly product mix: brackets (B) and housings (H).
Solves Faulty Draft 1.1 and the corrected Model 1.1 with HiGHS
(through SciPy), then checks both plans against the written
requirements without using the solver.

Tested with Python 3.13 and SciPy 1.18:  pip install scipy
"""
from scipy.optimize import linprog

products = ["B", "H"]
profit = {"B": 40.0, "H": 60.0}      # c_p   [USD/unit]
machining = {"B": 1.0, "H": 2.0}     # a_mp  [h/unit]
assembly = {"B": 1.0, "H": 1.0}      # a_ap  [h/unit]
cap = {"machining": 100.0,           # u_r   [h/week]
       "assembly": 80.0}
max_sales = {"B": 50.0, "H": 30.0}   # d_p   [units/week]


def solve(with_bracket_limit: bool) -> tuple[dict, float, str]:
    """Maximize contribution (linprog minimizes, so negate c)."""
    c = [-profit[p] for p in products]
    A = [[machining[p] for p in products],
         [assembly[p] for p in products],
         [0.0, 1.0]]                          # x_H <= d_H
    b = [cap["machining"], cap["assembly"], max_sales["H"]]
    if with_bracket_limit:
        A.append([1.0, 0.0])                  # x_B <= d_B
        b.append(max_sales["B"])
    res = linprog(c, A_ub=A, b_ub=b, bounds=[(0, None)] * 2,
                  method="highs")
    assert res.status == 0, res.message       # 0 means optimal
    return dict(zip(products, res.x)), -res.fun, res.message


def violations(x: dict, tol: float = 1e-6) -> list[str]:
    """Check a plan against every written requirement, no solver."""
    found = []
    use_m = sum(machining[p] * x[p] for p in products)
    use_a = sum(assembly[p] * x[p] for p in products)
    if use_m > cap["machining"] + tol:
        found.append(f"machining {use_m:.1f} h over capacity")
    if use_a > cap["assembly"] + tol:
        found.append(f"assembly {use_a:.1f} h over capacity")
    for p in products:
        if x[p] > max_sales[p] + tol:
            found.append(f"{p} = {x[p]:.1f} > sales limit "
                         f"{max_sales[p]:.0f}")
        if x[p] < -tol:
            found.append(f"{p} is negative")
    return found


cases = [("Faulty Draft 1.1", False), ("Model 1.1", True)]
for name, full in cases:
    x, value, status = solve(full)
    print(f"{name}: B = {x['B']:.1f}, H = {x['H']:.1f}, "
          f"{value:,.0f} USD/week")
    print(f"  solver: {status.split('(')[-1].rstrip(')')}")
    print(f"  requirement check: {violations(x) or 'all satisfied'}")
