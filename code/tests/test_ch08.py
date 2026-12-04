"""Property-based, metamorphic and golden-master tests (Chapter 8)."""
import json
from dataclasses import replace
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from aior.data.kestrelwood import facility_data
from aior.models import cfl, plant_pulp, plant_pyomo
from aior.verify import cfl_checks
from aior.verify.plant_checks import dual_certificate, feasibility
from tests.strategies import plants_wide

plants = plants_wide()


@given(D=plants)
def test_every_plan_is_feasible_and_certified(D):
    sol = plant_pyomo.solve(D)
    assert feasibility(D, sol) == []
    cert = dual_certificate(D, sol)
    assert cert["dual_sign_errors"] == 0
    assert cert["max_dual_infeasibility"] <= 1e-6
    assert cert["max_complementarity_violation"] <= 1e-6
    assert cert["dual_objective"] == pytest.approx(sol.objective,
                                                   rel=1e-7)
    assert plant_pulp.solve(D).objective == pytest.approx(
        sol.objective, rel=1e-7)


@given(D=plants, factor=st.floats(1.0, 2.0))
def test_more_capacity_never_hurts(D, factor):
    more = replace(D, u={k: factor * v for k, v in D.u.items()})
    assert plant_pyomo.solve(more).objective >= \
        plant_pyomo.solve(D).objective - 1e-6


@given(D=plants, lam=st.floats(0.1, 10.0))
def test_money_units_do_not_matter(D, lam):
    def scale(d):
        return {k: lam * v for k, v in d.items()}
    cents = replace(D, c=scale(D.c), h=scale(D.h), k=scale(D.k))
    assert plant_pyomo.solve(cents).objective == pytest.approx(
        lam * plant_pyomo.solve(D).objective, rel=1e-7, abs=1e-6)


@settings(max_examples=30)
@given(seed=st.integers(0, 10**6), n_sites=st.integers(2, 5),
       n_customers=st.integers(3, 12))
def test_cfl_formulations_agree_with_enumeration(seed, n_sites,
                                                 n_customers):
    F = facility_data(seed, n_sites, n_customers)
    best, _ = cfl_checks.enumerate_optimum(F)
    for strong in (False, True):
        r = cfl.solve(cfl.build(F, strong))
        assert r.objective == pytest.approx(best, rel=1e-4)


@pytest.mark.parametrize("layer", [plant_pyomo, plant_pulp])
def test_infeasible_instance_is_reported(layer):
    from aior.data.kestrelwood import plant_data
    D = replace(plant_data(), W=1.0)       # end stock needs 3.2 m2
    with pytest.raises(RuntimeError):
        layer.solve(D)


def test_golden_master():
    from ch08.golden import GOLDEN, snapshot
    gold, now = json.loads(Path(GOLDEN).read_text()), snapshot()
    assert now["data"] == gold["data"]
    for key, value in gold["optimum"].items():
        assert now["optimum"][key] == pytest.approx(value, rel=1e-9)


@pytest.mark.parametrize("path", sorted(
    (Path(__file__).parents[1] / "prompts").glob("*.txt")),
    ids=lambda p: p.stem)
def test_prompt_templates_are_well_formed(path):
    from aior.prompts import PromptTemplate
    t = PromptTemplate.load(path)
    assert t.id and t.version and t.user
    t.render(**{f: "x" for f in t.fields})   # no missing fields


# Regression case from the editorial review (December 2026): values of
# different types must not share a fingerprint.
def test_fingerprint_distinguishes_types():
    from aior.repro import fingerprint
    assert fingerprint(1.0) != fingerprint("1.0")
    assert fingerprint(1) != fingerprint(1.0)
    assert fingerprint([1, 2]) != fingerprint((1, 2))
    assert fingerprint({"a": 1.0}) == fingerprint({"a": 1.0})
