"""Chapter 22: the catalog points at real exhibits, the disguise is
exact and hides the listed secrets, the fairness rules do what they
claim, and the release, provenance and register checks hold."""
import re
from itertools import pairwise
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from aior.data.kestrelwood import plant_data, shortage
from aior.models import allocate as al
from aior.models import plant_pyomo as pp
from aior.risk import catalog as cg
from aior.risk import provenance as pv
from aior.risk import register as rg
from aior.risk import share as sh
from aior.risk.release import REQUIRED, Check, Release, blockers
from aior.verify import plant_checks as pc

ROOT = Path(__file__).parents[1]
BOOK = ROOT.parent / "chapters"
D = plant_data()
S0 = pp.solve(D)
C = shortage()


@pytest.mark.skipif(not BOOK.is_dir(),
                    reason="needs the book's LaTeX chapters, which the "
                           "companion repository does not include")
def test_every_exhibit_is_a_faulty_draft_in_the_book():
    text = "".join(p.read_text() for p in BOOK.glob("ch*.tex"))
    labels = set(re.findall(r"faultybox\}\[label=([\w:-]+)\]", text))
    assert {e.label for e in cg.EXHIBITS} <= labels
    assert set(cg.by_mode()) == set(cg.MODES)


@settings(max_examples=12, deadline=None)
@given(st.binary(min_size=8, max_size=32))
def test_restored_plan_is_certified_optimal_on_the_real_data(secret):
    """The LP may have several optimal plans, so the restored plan need
    not equal S0; it must be optimal for the real data, which the
    Chapter 5 dual certificate proves."""
    K = sh.make_key(secret, D)
    S1 = sh.restore(pp.solve(sh.obfuscate(D, K)), K)
    cert = pc.dual_certificate(D, S1)
    assert pc.feasibility(D, S1) == []
    assert cert["max_dual_infeasibility"] < 1e-6
    assert cert["dual_sign_errors"] == 0
    assert abs(cert["primal_objective"] - S0.objective) < 1e-6
    assert abs(cert["dual_objective"] - S0.objective) < 1e-6


def test_leak_check_finds_raw_values_and_passes_disguise():
    S = sh.secrets_of(D, ["Kestrelwood"])
    assert len(sh.leaks(sh.payload(D), S)) == len(S.values)
    K = sh.make_key(b"test", D)
    assert sh.leaks(sh.payload(sh.obfuscate(D, K)), S) == []
    assert sh.leaks("cost 40.0, kestrelwood", S) == ["Kestrelwood",
                                                     "40"]


def test_fairness_rules_ship_the_supply_within_orders():
    for y in (al.equal_fill(C), al.equal_units(C), al.by_history(C)):
        assert abs(sum(y.values()) - C["supply"]) < 1e-6
        assert all(0 <= y[j] <= C["order"][j] + 1e-9 for j in y)


def test_equal_units_is_water_filling():
    y = al.equal_units(C)
    level = max(y.values())
    for j, v in y.items():
        assert abs(v - level) < 1e-9 or abs(v - C["order"][j]) < 1e-9


def test_a_guaranteed_fill_rate_never_raises_margin():
    vals = [al.solve(C, f)[0] for f in (0.0, 0.3, 0.5, 0.7)]
    assert all(a >= b - 1e-6 for a, b in pairwise(vals))


def test_release_rules():
    ok = Release("m", "1", "0123456789ab", "author", "reviewer",
                 tuple(Check(n, True, "x") for n in REQUIRED),
                 ("code",), {"code": "tests"}, ("none known",))
    assert blockers(ok) == []
    from dataclasses import replace
    assert blockers(replace(ok, approver="author"))
    assert blockers(replace(ok, ai_checked={}))
    assert blockers(replace(ok, checks=ok.checks[:2]))


def test_every_ai_file_is_accounted_for():
    assert pv.scan(ROOT)["unaccounted"] == []
    assert pv.third_party(ROOT) == []


def test_register_covers_every_failure_mode():
    rows = rg.load(ROOT / "templates" / "risk_register.v1.csv")
    assert rg.problems(rows, ROOT) == []


# Regression case from the editorial review (December 2026): the
# allocations are continuous; whole housings must stay feasible.
def test_whole_unit_allocations_are_feasible():
    for y in [al.solve(C)[1], al.equal_fill(C), al.equal_units(C),
              al.by_history(C)]:
        w = al.whole_units(C, y)
        assert all(isinstance(v, int) for v in w.values())
        assert sum(w.values()) <= C["supply"]
        assert all(0 <= w[j] <= C["order"][j] for j in w)
        assert all(abs(w[j] - y[j]) < 1 for j in w)
