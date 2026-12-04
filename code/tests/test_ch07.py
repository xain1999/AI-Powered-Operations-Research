"""Tests for nonlinear and multi-objective models (Chapter 7).
Ipopt and Couenne must be installed (Appendix B)."""
import shutil

import pytest

from aior.data.kestrelwood import (facility_data, facility_emissions,
                                   lot_data, supplier_data)
from aior.models import biobjective as bo
from aior.models import lotsize, sourcing
from aior.solvers import use_idaes_binaries

use_idaes_binaries()
needs = pytest.mark.skipif(not shutil.which("ipopt")
                           or not shutil.which("couenne"),
                           reason="Ipopt/Couenne not installed")


@needs
def test_ipopt_matches_kkt_solution():
    L = lot_data()
    a, b = lotsize.solve_ipopt(L), lotsize.solve_kkt(L)
    for p in L.D:
        assert a[p] == pytest.approx(b[p], rel=1e-6)
    assert a["lambda"] == pytest.approx(b["lambda"], rel=1e-5)
    used = sum(L.b[p] * b[p] / 2 for p in L.D)
    assert used == pytest.approx(L.V, rel=1e-9)   # constraint tight


@needs
def test_local_solver_can_stop_at_a_worse_local_minimum():
    S = supplier_data()
    best = min(sourcing.cost(S, q) for q in sourcing.vertices(S))
    glob = sourcing.solve(S, "couenne")
    assert glob["cost"] == pytest.approx(best, rel=1e-6)
    bad = sourcing.solve(S, "ipopt", {"S1": 0, "S2": 0, "S3": 1750})
    assert bad["status"] == "optimal" and bad["cost"] > best * 1.1


def test_price_interval_flags_unsupported_points():
    pts = [(0.0, 10.0), (6.0, 6.0), (10.0, 0.0)]   # middle above line
    assert bo.price_interval(pts[1], pts) is None
    assert bo.price_interval((4.0, 6.0), [pts[0], (4.0, 6.0),
                                          pts[2]]) is not None


def test_frontier_contains_an_unsupported_point():
    F = facility_data()
    g, e = facility_emissions(F)
    c0, e0 = bo.extreme(F, g, e, "cost"), bo.extreme(F, g, e,
                                                    "emissions")
    assert c0[0] < e0[0] and c0[1] > e0[1]      # a real trade-off
    caps = [e0[1] + k * (c0[1] - e0[1]) / 24 for k in range(25)]
    P = bo.nondominated([c0, e0] + bo.epsilon_constraint(F, g, e,
                                                         caps))
    assert len(P) == 7
    assert sum(bo.price_interval(p, P) is None for p in P) == 1


# Regression cases from the editorial review (December 2026): the KKT
# solution must respect the lower bound Q >= 1 of Model 7.1.
def test_kkt_respects_the_lower_bound_on_lot_size():
    from aior.data.kestrelwood import LotData
    from aior.models.lotsize import solve_kkt
    L = LotData(D={"A": 1.0}, K={"A": 1.0}, H={"A": 8.0},
                b={"A": 1.0}, V=10.0)
    sol = solve_kkt(L)
    assert sol["A"] == 1.0 and sol["lambda"] == 0.0


def test_kkt_refuses_space_below_the_smallest_lots():
    import pytest

    from aior.data.kestrelwood import LotData
    from aior.models.lotsize import solve_kkt
    L = LotData(D={"A": 100.0}, K={"A": 50.0}, H={"A": 1.0},
                b={"A": 4.0}, V=1.0)
    with pytest.raises(ValueError):
        solve_kkt(L)


def test_kkt_matches_bounded_solution_when_space_is_tight():
    from aior.data.kestrelwood import LotData
    from aior.models.lotsize import solve_kkt
    # one product's free optimum is below 1; the other needs the space
    L = LotData(D={"A": 1.0, "B": 1000.0}, K={"A": 1.0, "B": 100.0},
                H={"A": 8.0, "B": 2.0}, b={"A": 1.0, "B": 1.0}, V=50.0)
    sol = solve_kkt(L)
    assert sol["A"] == 1.0
    assert abs(L.b["A"] * sol["A"] / 2 + L.b["B"] * sol["B"] / 2
               - L.V) < 1e-6
