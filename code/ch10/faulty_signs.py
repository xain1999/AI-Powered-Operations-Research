"""Faulty Draft 10.1 -- flow conservation written as inflow - outflow
= b, with b > 0 at the warehouses. Solved on the two-way road network
and on a copy in which some roads are one-way."""
from dataclasses import replace

import numpy as np
from scipy.optimize import linprog

from aior.data.kestrelwood import road_network
from aior.models.netflow import incidence, lp
from aior.verify.flow_checks import check


def draft(N):
    """[AI exhibit - constructed]"""
    A = -incidence(N)                     # rows: inflow - outflow
    res = linprog([N.cost[a] / 100 for a in N.arcs], A_eq=A,
                  b_eq=[N.b[n] for n in N.nodes],
                  bounds=[(0, N.cap[a]) for a in N.arcs],
                  method="highs")
    return res, dict(zip(N.arcs, res.x if res.x is not None
                         else [0] * len(N.arcs), strict=True))


two_way = road_network()
rng = np.random.default_rng(1)
drop = {a for a in two_way.arcs if a[0] < a[1] and rng.random() < 0.15}
one_way = replace(two_way, arcs=[a for a in two_way.arcs
                                 if a not in drop])
for label, N in (("two-way roads", two_way), ("15% one-way", one_way)):
    right = lp(N)
    res, flow = draft(N)
    got = f"{res.fun:,.2f}" if res.status == 0 else res.message[:30]
    print(f"{label}: correct {right.cost:,.2f}; draft {got}")
    if res.status == 0:
        bad = check(N, flow)
        out_w1 = sum(x for (u, _), x in flow.items() if u == "W1")
        in_w1 = sum(x for (_, v), x in flow.items() if v == "W1")
        print(f"  checker: {len(bad)} violations, e.g.\n    {bad[0]}")
        print(f"  W1 ships {out_w1:,.0f} and receives {in_w1:,.0f}")
