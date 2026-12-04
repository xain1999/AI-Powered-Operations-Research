"""Exact-method agreement, heuristic validity and checker tests
(Chapter 11)."""
import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from aior.data.kestrelwood import delivery_cluster
from aior.models import tsp
from aior.verify.tour_checks import check


@settings(max_examples=20)
@given(seed=st.integers(0, 10**6), n=st.integers(4, 10))
def test_milp_and_dynamic_program_agree(seed, n):
    D = delivery_cluster(seed, n).D
    z, tour, _ = tsp.exact(D)
    assert check(tour, n + 1) == []
    assert tsp.length(D, tour) == pytest.approx(z, abs=1e-6)
    assert z == pytest.approx(tsp.held_karp(D), abs=1e-6)


@settings(max_examples=20)
@given(seed=st.integers(0, 10**6), n=st.integers(5, 30))
def test_heuristics_return_valid_tours_no_better_than_optimal(seed, n):
    D = delivery_cluster(seed, n).D
    opt = tsp.exact(D)[0]
    nn = tsp.nearest_neighbor(D)
    for t in (nn, tsp.two_opt(D, nn),
              tsp.anneal(D, nn, np.random.default_rng(seed), 5000)):
        assert check(t, n + 1) == []
        assert tsp.length(D, t) >= opt - 1e-6


def test_two_opt_result_is_a_local_optimum():
    D = delivery_cluster(n=40).D
    t = tsp.two_opt(D, tsp.nearest_neighbor(D))
    L, n = tsp.length(D, t), len(t)
    for i in range(1, n - 1):
        for j in range(i + 1, n):
            u = t[:i] + t[i:j + 1][::-1] + t[j + 1:]
            assert tsp.length(D, u) >= L - 1e-9


def test_checker_finds_missing_and_repeated_stops():
    assert any("never visited" in b for b in check([0, 1, 2], 4))
    assert any("2 times" in b for b in check([0, 1, 1, 2], 3))
    assert any("start" in b for b in check([1, 0, 2], 3))


# Regression cases from the editorial review (December 2026): tours too
# small for a 2-opt move, and invalid annealing parameters.
def test_small_tours_are_returned_unchanged():
    import numpy as np

    from aior.models.tsp import anneal, two_opt
    D = np.array([[0, 1, 2], [1, 0, 1], [2, 1, 0]], dtype=float)
    assert two_opt(D, [0, 1, 2]) == [0, 1, 2]
    assert two_opt(D[:2, :2], [0, 1]) == [0, 1]
    rng = np.random.default_rng(0)
    assert anneal(D, [0, 2, 1], rng, moves=10) == [0, 2, 1]


def test_annealing_rejects_invalid_parameters():
    import numpy as np
    import pytest

    from aior.models.tsp import anneal
    D = np.ones((6, 6)) - np.eye(6)
    rng = np.random.default_rng(0)
    for kw in ({"moves": 0}, {"t0": 0.0}, {"t_end": 0.0},
               {"t0": 1.0, "t_end": 2.0}):
        with pytest.raises(ValueError):
            anneal(D, list(range(6)), rng, **kw)
