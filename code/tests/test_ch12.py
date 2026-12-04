"""Cross-implementation and bound tests (Chapter 12)."""
import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from aior.data.kestrelwood import capacity_data, demand_scenarios
from aior.models import capacity as cp

C = capacity_data()


@settings(max_examples=20)
@given(seed=st.integers(0, 10**6), n=st.integers(1, 40))
def test_bounds_hold_on_every_sample(seed, n):
    xi = demand_scenarios(C, n, seed)
    K, v = cp.saa(C, xi)
    # the independent evaluator reproduces the Pyomo objective
    assert cp.evaluate(C, K, xi).mean() == pytest.approx(v, rel=1e-6)
    # perfect information >= stochastic >= any fixed plan, in sample
    assert cp.wait_and_see(C, xi).mean() >= v - 1e-6
    assert v >= cp.evaluate(C, cp.mean_value(C), xi).mean() - 1e-6


@settings(max_examples=30)
@given(gamma=st.floats(0, 4))
def test_robust_lp_matches_closed_form(gamma):
    delta = {p: 0.4 * C.mu[p] for p in C.products}
    a, b = cp.robust(C, gamma, delta), cp.robust_closed_form(C, gamma,
                                                            delta)
    for r in C.resources:
        assert a[r] == pytest.approx(b[r], rel=1e-7)


def test_generator_matches_the_stated_moments():
    X = demand_scenarios(C, 200_000, seed=7)
    mu = np.array([C.mu[p] for p in C.products])
    assert np.allclose(X.mean(0) / mu, 1, atol=0.005)
    assert np.allclose(X.std(0) / X.mean(0), C.cv, atol=0.005)
