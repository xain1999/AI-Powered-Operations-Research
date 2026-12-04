"""Cross-method, certificate and checker tests (Chapter 10)."""
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from aior.data.kestrelwood import road_candidates, road_network
from aior.models import netflow
from aior.verify.flow_checks import check, negative_cycle


@settings(max_examples=30)
@given(seed=st.integers(0, 10**6), n=st.integers(10, 60))
def test_lp_and_network_simplex_agree_and_are_certified(seed, n):
    N = road_network(seed, n)
    a, b = netflow.lp(N), netflow.network_simplex(N)
    assert a.cost == pytest.approx(b.cost, abs=0.005)
    for r in (a, b):
        assert check(N, r.flow) == []
        assert negative_cycle(N, r.flow) is None
    assert all(abs(x - round(x)) < 1e-6 for x in a.flow.values())


def test_certificate_rejects_a_plan_with_the_wrong_costs():
    from dataclasses import replace
    N = road_network()
    straight = {(u, v): netflow.new_road_cents(N, u, v, winding=1.0)
                for u, v in N.arcs}
    flow = netflow.network_simplex(replace(N, cost=straight)).flow
    assert check(N, flow) == []
    found = negative_cycle(N, flow)
    assert found is not None and found[1] < 0


def test_checker_rejects_reversed_flows():
    N = road_network()
    flow = netflow.lp(N).flow
    reversed_flow = {(u, v): flow[v, u] for u, v in N.arcs}
    assert any("node W1" in b for b in check(N, reversed_flow))


def test_design_milp_matches_enumeration_on_four_candidates():
    from itertools import combinations
    N = road_network()
    cand, fixed = road_candidates(N, k=4, seed=7)
    z, _ = netflow.design(N, cand, fixed, 2500)
    best = min(_enum(N, list(s), fixed)
               for k in range(5) for s in combinations(cand, k))
    assert z == pytest.approx(best, abs=0.01)


def _enum(N, roads, fixed):
    from dataclasses import replace
    both = roads + [(v, u) for u, v in roads]
    cost = dict(N.cost)
    for u, v in roads:
        cost[u, v] = cost[v, u] = netflow.new_road_cents(N, u, v)
    M = replace(N, arcs=N.arcs + both, cost=cost,
                cap=N.cap | dict.fromkeys(both, 2500))
    return netflow.network_simplex(M).cost + sum(fixed[a]
                                                 for a in roads)


# Regression case from the editorial review (December 2026): a sparse
# flow dictionary that omits unused arcs must still be certified on
# the whole network, and flow on an arc that does not exist is an error.
def _triangle():
    from aior.data.kestrelwood import RoadNetwork
    arcs = [("s", "t"), ("s", "m"), ("m", "t")]
    return RoadNetwork(nodes=["s", "m", "t"], b={"s": 1, "m": 0, "t": -1},
                       arcs=arcs, cost={("s", "t"): 10, ("s", "m"): 1,
                                        ("m", "t"): 1},
                       cap={a: 5 for a in arcs},
                       xy={"s": (0, 0), "m": (1, 1), "t": (2, 0)})


def test_sparse_flow_is_certified_on_every_arc():
    N = _triangle()
    sparse = {("s", "t"): 1.0}          # the cheap path s-m-t omitted
    assert check(N, sparse) == []
    assert negative_cycle(N, sparse) is not None   # not optimal


def test_flow_on_a_missing_arc_is_rejected():
    N = _triangle()
    assert any("not in the network" in b
               for b in check(N, {("s", "t"): 1.0, ("t", "s"): 0.0}))
