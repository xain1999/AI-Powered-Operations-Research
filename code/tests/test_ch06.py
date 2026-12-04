"""Tests for facility location (Chapter 6)."""
import pytest

from aior.data.kestrelwood import facility_data
from aior.models import cfl
from aior.verify import cfl_checks as cc

F = facility_data()


def test_milp_matches_complete_enumeration():
    best, sites = cc.enumerate_optimum(F)
    for strong in (False, True):
        r = cfl.solve(cfl.build(F, strong))
        assert r.objective == pytest.approx(best, rel=1e-6)
        assert sorted(r.open_sites) == sorted(sites)
        assert cc.feasibility(F, r.open_sites, r.flows) == []


def test_strong_relaxation_is_never_weaker():
    for n, k in [(8, 40), (15, 100)]:
        G = facility_data(n_sites=n, n_customers=k)
        weak = cfl.solve(cfl.build(G, False, relax=True)).objective
        strong = cfl.solve(cfl.build(G, True, relax=True)).objective
        assert strong >= weak - 1e-6


def test_guessed_big_m_is_detected_and_costs_money():
    results = {}
    for M in (500.0, None):
        m = cfl.build(F)
        cfl.add_min_shipment(m, F, lot=150.0, M=M)
        r = cfl.solve(m)
        results[M] = (r.objective, cc.binding_big_m(F, r.flows,
                                                    m.big_m))
    assert results[500.0][0] > results[None][0] + 1.0
    assert len(results[500.0][1]) > 0 and results[None][1] == []


def test_tiny_instance_by_hand():
    from aior.data.kestrelwood import FacilityData
    G = FacilityData(
        sites=["A", "B"], customers=["k"],
        fixed={"A": 100.0, "B": 10.0}, capacity={"A": 10, "B": 10},
        demand={"k": 10.0}, cost={("A", "k"): 1.0, ("B", "k"): 5.0},
        xy={})
    r = cfl.solve(cfl.build(G))          # A: 110, B: 60 -> open B
    assert r.open_sites == ["B"] and r.objective == pytest.approx(60)
