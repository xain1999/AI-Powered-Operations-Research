"""Known-solution, cross-method and checker tests (Chapter 9)."""
from hypothesis import given, settings
from hypothesis import strategies as st

from aior.data.kestrelwood import ft06, machine_shop
from aior.models import jobshop
from aior.verify.schedule_checks import check, lower_bound


def test_both_methods_find_the_known_optimum_of_ft06():
    S = ft06()
    for solve in (jobshop.cp_sat, jobshop.milp):
        r = solve(S, 60)
        assert round(r.makespan) == 55            # Fisher-Thompson
        assert check(S, r.start, r.makespan, tol=1e-4) == []


def test_checker_finds_each_kind_of_fault():
    S = ft06()
    r = jobshop.cp_sat(S)
    start = dict(r.start)
    start[0, 1] = start[0, 0]                     # breaks precedence
    assert any("before op 0" in b for b in check(S, start, 55))
    assert any("reported makespan" in b
               for b in check(S, r.start, 54))
    j, k = 0, 0                                   # put two ops on top
    other = next(o for o in r.start if o[0] != j
                 and S.jobs[o[0]][o[1]][0] == S.jobs[j][k][0])
    clash = dict(r.start)
    clash[other] = clash[j, k]
    assert any("overlap" in b for b in check(S, clash, 55))


@settings(max_examples=15)
@given(seed=st.integers(0, 10**6), n=st.integers(2, 4),
       m=st.integers(2, 3))
def test_cp_and_milp_agree_on_small_shops(seed, n, m):
    S = machine_shop(seed, n, m)
    a, b = jobshop.cp_sat(S, 20), jobshop.milp(S, 20)
    assert a.status == "OPTIMAL" and round(b.makespan) == a.makespan
    assert a.makespan >= lower_bound(S)
    assert check(S, a.start, a.makespan) == []


# Regression case from the editorial review (December 2026): Model 9.1
# has integer start times in [0, H - p]; the checker enforces them.
def test_fractional_or_out_of_horizon_start_is_rejected():
    from aior.data.kestrelwood import ShopData
    one = ShopData("one", [[(0, 1)]])          # one 1-minute operation
    assert any("integer" in b for b in check(one, {(0, 0): 0.5}, 1.5))
    assert any("horizon" in b for b in check(one, {(0, 0): 3.0}, 4.0))
    assert any("finite" in b for b in check(one, {(0, 0): float("nan")},
                                            1.0))
    assert not any("integer" in b for b in
               check(one, {(0, 0): 0.5}, 1.5, integer=False))
