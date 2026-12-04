"""Listing 6.3 -- weak versus strong linking on growing instances.
Root gap and node counts are reproducible; wall-clock times depend on
the machine and are reported only for comparison within one run."""
import time
from pathlib import Path

from aior.data.kestrelwood import facility_data
from aior.models import cfl

rows = []
for n, k in [(8, 40), (15, 100), (25, 200), (40, 300)]:
    F = facility_data(n_sites=n, n_customers=k)
    for strong in (False, True):
        lp = cfl.solve(cfl.build(F, strong, relax=True))
        start = time.perf_counter()
        r = cfl.solve(cfl.build(F, strong))
        secs = time.perf_counter() - start
        gap = (r.objective - lp.objective) / r.objective
        name = "strong" if strong else "weak"
        print(f"{n:2}x{k:<3} {name:6} root gap {gap:6.2%}  "
              f"nodes {r.nodes:3}  {secs:5.1f} s  {r.status}")
        rows.append(f"{n} $\\times$ {k} & {name} & {100 * gap:.2f} & "
                    f"{r.nodes} & {secs:.1f} & {r.objective:,.0f}\\\\")
(Path(__file__).parent / "tab_strength.tex").write_text(
    "\n".join(rows) + "\n")
