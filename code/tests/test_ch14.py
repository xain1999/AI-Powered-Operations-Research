"""Chapter 14: the diagnostics find what was planted, and nothing
else, on models small enough to check by hand."""
import pyomo.environ as pyo
from hypothesis import given
from hypothesis import strategies as st

from aior import diagnose as dg
from aior.data.kestrelwood import PlantData
from aior.models import plant_pyomo as pp


def conflict(a: float, b: float) -> pyo.ConcreteModel:
    """x >= a and x <= b, plus a constraint that plays no part."""
    m = pyo.ConcreteModel()
    m.x = pyo.Var(within=pyo.NonNegativeReals)
    m.y = pyo.Var(within=pyo.NonNegativeReals)
    m.low = pyo.Constraint(expr=m.x >= a)
    m.high = pyo.Constraint(expr=m.x <= b)
    m.other = pyo.Constraint(expr=m.x + m.y <= 100)
    m.obj = pyo.Objective(expr=m.x + m.y, sense=pyo.maximize)
    return m


def test_iis_is_the_planted_conflict():
    assert sorted(dg.iis(conflict(5, 3))) == ["high", "low"]


@given(st.floats(0, 50), st.floats(0, 50))
def test_elastic_violation_is_the_gap(a, b):
    total = sum(abs(v) for v in dg.elastic(conflict(a, b)).values())
    assert abs(total - max(0.0, a - b)) < 1e-6


def test_unbounded_direction_found():
    m = pyo.ConcreteModel()
    m.x = pyo.Var(within=pyo.NonNegativeReals)
    m.y = pyo.Var(within=pyo.NonNegativeReals)
    m.c = pyo.Constraint(expr=m.x - m.y <= 1)
    m.d = pyo.Constraint(expr=m.x <= 4)
    m.obj = pyo.Objective(expr=m.x + m.y, sense=pyo.maximize)
    assert dg.unbounded_directions(m) == ["y"]


def test_known_solution_of_chapter_4():
    tiny = PlantData(weeks=[1], c={"H": 60.0}, h={"H": 1.5},
                     b={"H": 0.1}, a={("m", "H"): 2.0},
                     u={("m", 1): 100.0}, o={"m": 20.0},
                     k={"m": 45.0}, d={("H", 1): 60},
                     l={("H", 1): 10}, I0={"H": 10}, W=100.0)
    assert abs(dg.solve(pp.build(tiny)).objective - 2985.0) < 1e-6


def test_missing_keys_and_integrality():
    assert dg.missing_keys({(1, "a"): 0}, [1, 2], ["a"]) == [(2, "a")]
    m = pyo.ConcreteModel()
    m.y = pyo.Var(within=pyo.Binary, initialize=1e-7)
    m.z = pyo.Var(within=pyo.Binary, initialize=1.0)
    assert dg.integrality(m) == [("y", 1e-7)]
