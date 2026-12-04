"""Chapter 21: the data checks find the planted defects, the model
agrees with a dynamic program on small instances and with the
checker on the full one, and the checker catches the drafted
errors."""
from dataclasses import replace

from hypothesis import given, settings
from hypothesis import strategies as st

from aior.data.kestrelwood import procurement_raw
from aior.models import procure
from aior.project import intake as ik
from aior.project.intake import ProcureData
from aior.verify import procure_checks as pc

D, LOG = ik.clean(procurement_raw())


def test_validation_finds_each_planted_defect():
    found = {(x.check, x.where) for x in ik.validate(procurement_raw())}
    assert ("range", "demand K1 week 11") in found
    assert ("complete", "demand K2 week 9") in found
    assert ("unit", "quote S3 K2 from 0") in found


def test_clean_data_pass_every_check():
    assert len(LOG) == 5
    assert ik.validate(ik.to_raw(D)) == [] and ik.screen(D) == []


def test_screen_finds_too_little_starting_stock():
    low = replace(D, start={"K1": 200.0, "K2": 450.0})
    assert any(x.where == "item K1" for x in ik.screen(low))


def test_all_units_price_uses_the_highest_break_reached():
    assert pc.price(D, "S3", "K1", 399) == 19.80
    assert pc.price(D, "S3", "K1", 400) == 19.01


@st.composite
def tiny(draw) -> ProcureData:
    """One item, two suppliers, five weeks, small integer data."""
    weeks = list(range(1, 6))
    i = st.integers
    tiers = {}
    for s in ("A", "B"):
        p, b, cut = draw(i(8, 14)), draw(i(3, 6)), draw(i(1, 2))
        tiers[s, "X"] = [(0.0, float(p)), (float(b), float(p - cut))]
    return ProcureData(
        ["X"], ["A", "B"], weeks,
        {("X", t): float(draw(i(0, 6))) for t in weeks}, tiers,
        {"A": 0, "B": draw(i(1, 2))},
        {s: float(draw(i(6, 11))) for s in "AB"},
        {s: float(draw(i(0, 14))) for s in "AB"},
        {"X": draw(i(1, 3)) / 2}, {"X": 1.0},
        {"X": float(draw(i(0, 2)))}, {"X": float(draw(i(2, 5)))},
        {}, float(draw(i(14, 21))))


@settings(max_examples=60, deadline=None)
@given(tiny())
def test_model_equals_dynamic_program(T):
    rep, P = procure.solve(T)
    dp = pc.dp_optimum(T, 11)
    if P is None:
        assert dp == float("inf")
    else:
        assert abs(rep.objective - dp) < 1e-6
        assert pc.check(T, P.orders).violations == []


def test_checker_recomputes_the_models_cost():
    rep, P = procure.solve(D)
    v = pc.check(D, P.orders)
    assert v.violations == []
    assert abs(v.cost - rep.objective) < 1e-6


def test_checker_catches_the_drafted_errors():
    rep, P = procure.solve(D, tier_floor=False)
    assert pc.check(D, P.orders).cost > rep.objective + 1.0
    rep, P = procure.solve(D, arrive_after=1)
    assert any(b.startswith("stock") for b in
               pc.check(D, P.orders).violations)


def test_protected_plan_survives_any_lost_delivery():
    _, P = procure.solve(D, protect=("S3",))
    assert pc.exposure(D, P.orders, "S3")[0] == 0.0


# Regression case from the editorial review (December 2026): at a
# break both neighboring tiers were allowed, so a tier label did not
# name one price. Whole-unit tiers must not overlap and must cover
# every quantity from zero to the capacity.
def test_a_break_quantity_has_exactly_one_tier():
    import pyomo.environ as pyo
    m = procure.build(D)
    i, s, t = "K1", "S3", 1
    tier = D.tiers[s, i]
    for k in range(len(tier) - 1):
        nxt = tier[k + 1][0]
        m.z[i, s, t, k].set_value(1)
        for q, ok in ((nxt - 1, True), (nxt, False)):
            m.q[i, s, t, k].set_value(q)
            c = m.top[i, s, t, k]
            assert (pyo.value(c.body) <= pyo.value(c.upper)) == ok
