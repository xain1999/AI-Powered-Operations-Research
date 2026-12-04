"""Listing 7.2 -- Model 7.1 solved by Ipopt and from its KKT
conditions; the two must agree."""
from dataclasses import replace

from aior.data.kestrelwood import lot_data
from aior.models import lotsize

L = lot_data()
free = {p: (2 * L.K[p] * L.D[p] / L.H[p]) ** 0.5 for p in L.D}
need = sum(L.b[p] * q / 2 for p, q in free.items())
print(f"space at unconstrained EOQ: {need:.2f} m2 (limit {L.V:g})")
a, b = lotsize.solve_ipopt(L), lotsize.solve_kkt(L)
for p in sorted(L.D):
    print(f"  {p}: EOQ {free[p]:7.2f}  Ipopt {a[p]:7.2f}  "
          f"KKT {b[p]:7.2f}")
print(f"multiplier: Ipopt {a['lambda']:.2f}, KKT {b['lambda']:.2f}"
      " USD per m2-year")
print(f"annual cost: Ipopt {lotsize.total_cost(L, a):,.2f}, "
      f"KKT {lotsize.total_cost(L, b):,.2f} USD")
# the multiplier is a rate at V = 10; a whole extra m2 is a re-solve
c10 = lotsize.total_cost(L, b)
c11 = lotsize.total_cost(L, lotsize.solve_kkt(replace(L, V=L.V + 1)))
print(f"re-solved with {L.V + 1:g} m2: saves {c10 - c11:,.2f} USD/year")
