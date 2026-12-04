"""Section 10.7 -- the negative-cycle certificate applied to an
optimal plan and to a plan optimized with the wrong costs (straight
-line distances, ignoring that roads wind)."""
from dataclasses import replace

from aior.data.kestrelwood import road_network
from aior.models import netflow
from aior.verify.flow_checks import check, cost, negative_cycle

N = road_network()
good = netflow.network_simplex(N).flow
straight = {(u, v): netflow.new_road_cents(N, u, v, winding=1.0)
            for u, v in N.arcs}
wrong = netflow.network_simplex(replace(N, cost=straight)).flow
for label, flow in (("optimal plan", good),
                    ("plan from straight-line costs", wrong)):
    found = negative_cycle(N, flow)
    print(f"{label}: feasible {not check(N, flow)}, "
          f"cost {cost(N, flow):,.2f} USD")
    if found is None:
        print("  no negative cycle: certified optimal")
    else:
        cyc, cents = found
        print("  negative cycle:", " -> ".join(cyc))
        print(f"  each unit pushed around it changes the cost by "
              f"{cents / 100:+.2f} USD")
