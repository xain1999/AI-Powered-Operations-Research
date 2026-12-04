"""Chapter 23: the same transportation LP by simplex and by PDLP, with
the plans checked from the solution vector alone."""
from aior import outlook as ol

P = ol.transport(120, 160)
n, m = P.cost.shape
print(f"transportation LP: {n} sources x {m} sinks = {n * m:,} "
      "variables")
_, _, xs = ol.solve(P, "simplex")
ref = ol.residuals(P, xs)
for solver in ("simplex", "pdlp"):
    status, obj, x = ol.solve(P, solver)
    r = ol.residuals(P, x)
    print(f"{solver:8s} status {status}; reported {obj:,.4f}")
    print(f"  checked: cost {r['cost']:,.4f} "
          f"({r['cost'] - ref['cost']:+.4f})")
    print(f"  supply exceeded by {r['supply']:.1e}, demand missed by "
          f"{r['demand']:.1e} units")
