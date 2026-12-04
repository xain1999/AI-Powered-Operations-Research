"""Chapter 20: set covering integrality, the roster checker, and the
integrated plan against production-first on a small instance."""
from dataclasses import replace

from hypothesis import given, settings
from hypothesis import strategies as st

from aior.data.kestrelwood import Staff, finishing
from aior.models import roster
from aior.models import workforce as wf
from aior.verify import roster_checks as rc


@settings(max_examples=25, deadline=None)
@given(st.lists(st.integers(0, 6), min_size=24, max_size=24))
def test_day_shift_cover_lp_is_integral(req):
    lp = wf.cover(req, integer=False)
    ip = wf.cover(req, integer=True)
    assert abs(lp["shifts"] - ip["shifts"]) < 1e-6


def test_cyclic_cover_can_be_fractional():
    assert abs(wf.cover([1, 1, 1], 2, cyclic=True,
                        integer=False)["shifts"] - 1.5) < 1e-6


STAFF = Staff(["a", "b"], {"a", "b"}, set(), {"a": [], "b": []})


def test_checker_finds_rest_and_window_violations():
    days = list(range(1, 15))
    plan = {("a", 1): "E", ("a", 2): "D"}
    plan |= {("b", d): "D" for d in range(1, 7)}
    need = {(d, s): sum(v == s for (e, x), v in plan.items() if x == d)
            for d in days for s in "DEN"}
    bad = rc.check(STAFF, plan, need, days, 0, 14)
    assert any("rest" in b for b in bad)
    assert any("6 shifts on days 1-7" in b for b in bad)


def test_roster_passes_checker():
    days = list(range(1, 8))
    need = {(d, s): (1 if s in "DE" else 0) for d in days
            for s in "DEN"}
    staff = Staff(["a", "b", "c"], {"a", "b", "c"}, set(),
                  {"a": [1], "b": [], "c": []})
    out = roster.solve(staff, need, days, list("DEN"), 4, 5,
                       seconds=10)
    assert rc.check(staff, out["plan"], need, days, 4, 5) == []


def test_integrated_never_worse_than_production_first():
    F = finishing()
    small = replace(F, days=list(range(1, 6)),
                    products=["B", "F"])
    a = wf.solve(small, integrated=True)["total"]
    b = wf.solve(small, integrated=False)["total"]
    assert a <= b + 1e-6
