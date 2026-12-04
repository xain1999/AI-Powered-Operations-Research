"""Listing 4.3 -- necessary conditions for feasibility, computed from
the data before any model is solved. A failure proves the model
infeasible; passing proves nothing beyond these conditions."""
from aior.data.kestrelwood import PRODUCTS, RESOURCES, plant_data

D = plant_data()
T = D.weeks
print("Kestrelwood Plant 1, seed 2026, weeks", T)

# 1. Contracts never exceed forecast demand (C4 and C5 together).
bad = [(p, t) for p in PRODUCTS for t in T if D.l[p, t] > D.d[p, t]]
print("1. contract <= demand in every week:", "PASS" if not bad
      else f"FAIL {bad}")

# 2. Summing C3 over weeks and using C5, C7: total production of p
#    is at least its total contract volume. Hours must suffice.
print("2. hours for contract volume, per resource:")
for r in RESOURCES:
    need = sum(D.a[r, p] * D.l[p, t] for p in PRODUCTS for t in T)
    have = sum(D.u[r, t] + D.o[r] for t in T)
    print(f"   {r}: need {need:6.1f} h, have {have:6.1f} h"
          f"  {'PASS' if need <= have else 'FAIL'}")

# 3. C7 keeps at least I0 in stock at the end of week 4, and C6
#    requires that stock to fit in the warehouse.
space = sum(D.b[p] * D.I0[p] for p in PRODUCTS)
print(f"3. starting stock space {space:.2f} m2 <= W = {D.W:.0f} m2:",
      "PASS" if space <= D.W else "FAIL")

# Not a feasibility condition, but worth knowing before solving:
print("Hours needed to meet all forecast demand vs available:")
for r in RESOURCES:
    need = sum(D.a[r, p] * D.d[p, t] for p in PRODUCTS for t in T)
    reg = sum(D.u[r, t] for t in T)
    print(f"   {r}: {need:6.1f} h needed; {reg:6.1f} h regular, "
          f"{reg + len(T) * D.o[r]:6.1f} h with overtime")
