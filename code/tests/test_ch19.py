"""Chapter 19: the routing checker, the exact CVRP model against
brute force, and the benchmark files."""
import itertools
import math
from pathlib import Path

from hypothesis import given, settings
from hypothesis import strategies as st

from aior.models import vrp
from aior.verify import route_checks as rc


def brute_force(I: vrp.Instance) -> float:
    """Optimal CVRP length by trying every order and splitting it
    optimally into capacity-feasible routes (exact for tiny n)."""
    best = math.inf
    for order in itertools.permutations(range(1, I.n)):
        cost = [0.0] + [math.inf] * len(order)
        for i in range(len(order)):
            load, d = 0.0, 0.0
            for j in range(i, len(order)):
                load += I.demand[order[j]]
                if load > I.capacity:
                    break
                d = (I.dist(0, order[i]) if j == i else
                     d - I.dist(order[j - 1], 0)
                     + I.dist(order[j - 1], order[j]))
                d += I.dist(order[j], 0)
                cost[j + 1] = min(cost[j + 1], cost[i] + d)
        best = min(best, cost[-1])
    return best


pts = st.tuples(st.integers(0, 60), st.integers(0, 60))


@settings(max_examples=15, deadline=None)
@given(st.lists(pts, min_size=6, max_size=6, unique=True),
       st.lists(st.integers(1, 5), min_size=5, max_size=5))
def test_exact_cvrp_matches_brute_force(xy, dem):
    I = vrp.Instance("rand", [(float(a), float(b)) for a, b in xy],
                     [0.0, *map(float, dem)], 8.0, 5)
    r = vrp.cvrp_exact(I)
    assert rc.check(I, r["routes"]) == []
    assert abs(rc.length(I, r["routes"]) - brute_force(I)) < 1e-6


def test_checker_finds_each_kind_of_error():
    I = vrp.Instance("t", [(0, 0), (10, 0), (0, 10)], [0, 3, 3], 5.0,
                     2, [0, 0, 0], [100, 15, 100], 0.0, "exact")
    assert rc.check(I, [[1], [2]]) == []
    assert any("visited" in b for b in rc.check(I, [[1, 1], [2]]))
    assert any("load" in b for b in rc.check(I, [[1, 2]]))
    assert any("due" in b for b in rc.check(I, [[2, 1]]))


def test_benchmark_files():
    I = vrp.read("data/benchmarks/RC208.vrp", rounding="trunc1")
    ref = [[int(x) for x in line.split(":")[1].split()]
           for line in Path("data/benchmarks/RC208.sol").read_text()
           .splitlines() if line.startswith("Route")]
    assert rc.check(I, ref) == []
    assert abs(rc.length(I, ref) - 776.1) < 1e-6
