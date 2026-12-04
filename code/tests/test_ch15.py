"""Chapter 15: ranging and one-sided rates on an LP solved by hand.
max 3x + 2y  s.t.  x + y <= b,  x + 3y <= 9,  x <= 3,  x, y >= 0.
For 3 <= b <= 5 the optimum is x = 3, y = b - 3, value 3 + 2b; the
dual of the first row is 2 and its range is [3, 5]."""
import pyomo.environ as pyo
from hypothesis import given
from hypothesis import strategies as st

from aior import diagnose as dg
from aior import sensitivity as sn


def lp(b: float) -> pyo.ConcreteModel:
    m = pyo.ConcreteModel()
    m.x = pyo.Var(within=pyo.NonNegativeReals)
    m.y = pyo.Var(within=pyo.NonNegativeReals)
    m.first = pyo.Constraint(expr=m.x + m.y <= b)
    m.second = pyo.Constraint(expr=m.x + 3 * m.y <= 9)
    m.third = pyo.Constraint(expr=m.x <= 3)
    m.obj = pyo.Objective(expr=3 * m.x + 2 * m.y, sense=pyo.maximize)
    return m


def test_ranging_matches_hand_solution():
    r = sn.ranging(lp(4.0))["first"]
    assert abs(r.dual - 2.0) < 1e-9
    assert abs(r.lo - 3.0) < 1e-9 and abs(r.hi - 5.0) < 1e-9


@given(st.floats(3.0, 5.0))
def test_value_is_linear_inside_the_range(b):
    assert abs(dg.solve(lp(b)).objective - (3 + 2 * b)) < 1e-6


def test_rates_differ_at_a_degenerate_vertex():
    left, right = sn.rates(lambda d: lp(5.0 + d), step=0.1)
    assert abs(left - 2.0) < 1e-6 and abs(right) < 1e-6
