"""Listing 4.4 -- the one-product, one-resource, one-week instance
solved by hand in Section 4.7, checked with HiGHS.
Variables (in order): x produced, s sold, I end stock, v overtime h.
"""
from scipy.optimize import linprog


def solve(overtime_cost: float) -> list[float]:
    c = [0.0, -60.0, 1.5 * 1.0, overtime_cost]   # maximize -> negate
    A_ub = [[2.0, 0.0, 0.0, -1.0]]               # 2x <= 100 + v
    b_ub = [100.0]
    A_eq = [[1.0, -1.0, -1.0, 0.0]]              # 10 + x - s = I
    b_eq = [-10.0]
    bounds = [(0, None), (10, 60), (10, None), (0, 20)]
    r = linprog(c, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq,
                bounds=bounds, method="highs")
    assert r.status == 0, r.message
    return [*r.x.round(2), round(-r.fun, 2)]


for k in (45.0, 25.0):
    x, s, i, v, f = solve(k)
    print(f"overtime {k:.0f} USD/h: x={x}, s={s}, I={i}, v={v}, "
          f"contribution={f}")
