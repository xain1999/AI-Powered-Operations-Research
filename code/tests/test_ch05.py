"""Known-solution and certificate tests for Model 4.1 (Chapter 5)."""
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from aior.data.kestrelwood import PlantData, plant_data
from aior.models import plant_pulp, plant_pyomo
from aior.verify.plant_checks import dual_certificate, feasibility

ROOT = Path(__file__).resolve().parents[1]

TINY = PlantData(                       # Section 4.7, solved by hand
    weeks=[1], c={"H": 60.0}, h={"H": 1.5}, b={"H": 0.12},
    a={("m", "H"): 2.0}, u={("m", 1): 100.0}, o={"m": 20.0},
    k={"m": 45.0}, d={("H", 1): 60}, l={("H", 1): 10},
    I0={"H": 10}, W=1000.0)


@pytest.mark.parametrize("solve", [plant_pyomo.solve, plant_pulp.solve])
@pytest.mark.parametrize("cost, expected", [(45.0, 2985.0),
                                            (25.0, 3085.0)])
def test_tiny_instance_matches_hand_solution(solve, cost, expected):
    sol = solve(replace(TINY, k={"m": cost}))
    assert sol.objective == pytest.approx(expected)


def test_both_layers_reach_the_same_optimum():
    D = plant_data()
    a, b = plant_pyomo.solve(D), plant_pulp.solve(D)
    assert a.objective == pytest.approx(b.objective, rel=1e-9)
    assert feasibility(D, a) == [] and feasibility(D, b) == []


def test_dual_certificate_proves_optimality():
    D = plant_data()
    cert = dual_certificate(D, plant_pyomo.solve(D))
    assert cert["dual_sign_errors"] == 0
    assert cert["max_dual_infeasibility"] < 1e-7
    assert cert["max_complementarity_violation"] < 1e-7
    assert cert["dual_objective"] == pytest.approx(
        cert["primal_objective"], rel=1e-9)


def test_machining_is_the_bottleneck_as_predicted():
    D = plant_data()
    sol = plant_pyomo.solve(D)
    assert all(sol.duals["cap", ("m", t)] > 0 for t in D.weeks)


def test_faulty_balance_is_caught():
    out = subprocess.run([sys.executable, "ch05/faulty_balance.py"],
                         cwd=ROOT, capture_output=True, text=True,
                         check=True).stdout
    assert "16 violations" in out


# Regression cases from the editorial review (December 2026).
def _two_week_plan(x1: float, x2: float):
    """Two weeks, no starting stock, no contracted sales, no sales: a
    plan that should be judged only on its own variables."""
    from dataclasses import replace

    from aior.data.kestrelwood import plant_data
    from aior.models.solution import PlanSolution
    from aior.verify.plant_checks import contribution
    D = plant_data(n_weeks=2)
    D = replace(D, I0={p: 0 for p in D.c},
                l={k: 0 for k in D.l}, h={p: 0.0 for p in D.c})
    zero = {(p, t): 0.0 for p in D.c for t in D.weeks}
    x = dict(zero) | {("B", 1): x1, ("B", 2): x2}
    I = dict(zero) | {("B", 1): x1, ("B", 2): x1 + x2}
    v = {(r, t): 0.0 for r in D.o for t in D.weeks}
    sol = PlanSolution("test", 0.0, x, dict(zero), I, v)
    sol = replace(sol, objective=contribution(D, sol))
    return D, sol


def test_negative_production_is_rejected():
    from aior.verify.plant_checks import feasibility
    D, sol = _two_week_plan(1.0, -1.0)
    assert any("x" in b and "negative" in b for b in feasibility(D, sol))


def test_non_finite_values_are_rejected():
    from aior.verify.plant_checks import feasibility
    D, sol = _two_week_plan(float("nan"), 0.0)
    assert any("not finite" in b for b in feasibility(D, sol))


def test_certificate_handles_a_plan_with_nothing_positive():
    from dataclasses import replace

    from aior.verify.plant_checks import dual_certificate
    D, sol = _two_week_plan(0.0, 0.0)
    names = {"cap": [(r, t) for r in D.o for t in D.weeks],
             "ot": [(r, t) for r in D.o for t in D.weeks],
             "bal": [(p, t) for p in D.c for t in D.weeks],
             "ceil": [(p, t) for p in D.c for t in D.weeks],
             "contract": [(p, t) for p in D.c for t in D.weeks],
             "space": [(t,) for t in D.weeks],
             "endstock": [(p,) for p in D.c]}
    duals = {(n, k): 0.0 for n, ks in names.items() for k in ks}
    cert = dual_certificate(D, replace(sol, duals=duals))
    assert cert["max_complementarity_violation"] == 0.0
