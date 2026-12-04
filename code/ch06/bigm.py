"""Listing 6.4 -- minimum shipment lots with a guessed big-M
(Faulty Draft 6.1) and with M derived from bounds."""
from aior.data.kestrelwood import facility_data
from aior.models import cfl
from aior.verify import cfl_checks as cc

F = facility_data()
print(f"largest customer demand: {max(F.demand.values()):,.0f}")
for label, M in [("guessed M = 500", 500.0), ("derived M", None)]:
    m = cfl.build(F)
    cfl.add_min_shipment(m, F, lot=150.0, M=M)
    r = cfl.solve(m)
    hidden = cc.binding_big_m(F, r.flows, m.big_m)
    bad = cc.feasibility(F, r.open_sites, r.flows, lot=150)
    print(f"{label}: {r.status}, cost {r.objective:,.2f}")
    print(f"  open sites {r.open_sites}")
    print(f"  feasibility violations: {len(bad)}")
    print(f"  arcs held at M below their natural bound: {len(hidden)}")
