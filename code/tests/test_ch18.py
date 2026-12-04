"""Chapter 18: the network model against a hand-solved instance, its
checker against perturbed plans, and the MILP against its LP bound."""
from dataclasses import replace

from hypothesis import given, settings
from hypothesis import strategies as st

from aior import diagnose as dg
from aior.data.kestrelwood import SupplyData, supply_network
from aior.models import supply
from aior.verify import supply_checks as sc


def tiny(d1: int = 10, d2: int = 30) -> SupplyData:
    """One plant, DC and region; two weeks; one-week lead time."""
    return SupplyData(["S"], ["K"], ["D"], ["R"], [1, 2],
                      {"K": (0.0, 0.0), "D": (0.0, 0.0),
                       "R": (0.0, 0.0)},
                      {"K": 100.0}, {("S", "K"): 100.0}, {"D": 100.0},
                      {"D": 100.0}, {"S": 2.0}, 24.0,
                      {("K", "D"): 500.0}, {("D", "R"): 10.0},
                      {("S", "R", 1): d1, ("S", "R", 2): d2},
                      {("S", "D"): 5.0}, {("S", "D"): 20.0},
                      {("S", "D"): 5.0})


def test_hand_solution():
    # 35 pallets sent in week 1 on 2 trucks: 3,500 + 1,000 + 400 + 70
    assert abs(dg.solve(supply.build(tiny())).objective - 4970) < 1e-6


@settings(max_examples=20, deadline=None)
@given(st.integers(0, 15), st.integers(0, 60))
def test_tiny_closed_form(d1, d2):
    # week-2 stock must reach 20 after delivering d2
    send = max(0, 20 + d2 - (20 + 5 - d1))
    trucks = -(-send // 24)
    stock1, stock2 = 25 - d1, 25 - d1 - d2 + send
    want = (100 * send + 500 * trucks + 10 * (d1 + d2)
            + 2 * (stock1 + stock2))
    got = dg.solve(supply.build(tiny(d1, d2))).objective
    assert abs(got - want) < 1e-6


def test_checker_and_bounds_on_the_case():
    S = supply_network()
    m = supply.build(S)
    rep = dg.solve(m, mip_gap=1e-6)
    plan = supply.plan_of(m)
    assert sc.feasibility(S, plan) == []
    assert abs(sc.cost(S, plan) - rep.objective) < 1e-3
    lp = dg.solve(supply.build(S, integer_trucks=False)).objective
    assert lp <= rep.objective + 1e-6
    bad = replace(plan, y={k: v * 0.9 for k, v in plan.y.items()})
    assert sc.feasibility(S, bad)          # short deliveries are found
