"""Section 9.4 -- CP-SAT versus the disjunctive MILP on ft06 and on
Kestrelwood machine-shop instances, single thread, 30 s each. Every
schedule is checked; writes tab_compare.tex."""
from pathlib import Path

from aior.data.kestrelwood import ft06, machine_shop
from aior.models import jobshop
from aior.verify.schedule_checks import check, lower_bound

OUT = Path(__file__).parent
LIMIT = 30.0
shops = [ft06()] + [machine_shop(2026, n, m) for n, m in
                    ((10, 5), (10, 10), (15, 10), (20, 10))]
rows = []
for S in shops:
    lb = lower_bound(S)
    for solve in (jobshop.cp_sat, jobshop.milp):
        r = solve(S, LIMIT)
        ok = r.makespan is not None and not check(
            S, r.start, r.makespan, tol=1e-4)
        gap = (r.makespan - r.bound) / r.makespan if r.makespan else 1
        print(f"{S.name:8} LB {lb:4d}  {r.solver:10} {r.status:20}"
              f" best {r.makespan or float('nan'):7.1f}"
              f" bound {r.bound:7.1f}  gap {gap:6.1%}"
              f"  {r.seconds:5.1f} s  checked {'ok' if ok else 'FAIL'}")
        rows.append((S, lb, r, gap))

# the strongest bound known for each instance: LB or any solver's
strongest = {S.name: max([lb] + [r.bound for T, lb, r, _ in rows
                                 if T.name == S.name])
             for S, lb, r, _ in rows}
with open(OUT / "tab_compare.tex", "w") as fh:
    for S, lb, r, gap in rows:
        n = len(S.jobs)
        name = S.name if S.name == "ft06" else \
            f"{n} $\\times$ {S.n_machines}"
        cert = (r.makespan - strongest[S.name]) / r.makespan
        fh.write(f"{name} & {lb} & {r.solver} & "
                 f"{r.makespan:.0f} & {r.bound:.0f} & "
                 f"{100 * gap:.1f} & {100 * cert:.1f} & "
                 f"{r.seconds:.1f}\\\\\n")
