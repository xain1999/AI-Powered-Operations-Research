"""Faulty Draft 9.1 -- a CP-SAT draft for ft06 with a missing
precedence and a horizon that is too short, then the same draft
after its own suggested fix. Every schedule goes to the checker."""
from ortools.sat.python import cp_model

from aior.data.kestrelwood import ft06
from aior.models.jobshop import horizon
from aior.verify.schedule_checks import check, lower_bound


def draft(S, H):
    """[AI exhibit - constructed]"""
    m = cp_model.CpModel()
    start, end, machines = {}, {}, {}
    for j, job in enumerate(S.jobs):
        for k, (mach, d) in enumerate(job):
            s = m.new_int_var(0, H, f"s{j}_{k}")
            e = m.new_int_var(0, H, f"e{j}_{k}")
            iv = m.new_interval_var(s, d, e, f"o{j}_{k}")
            start[j, k], end[j, k] = s, e
            machines.setdefault(mach, []).append(iv)
        for k in range(len(job) - 2):          # chain the operations
            m.add(start[j, k + 1] >= end[j, k])
    for ivs in machines.values():
        m.add_no_overlap(ivs)
    cmax = m.new_int_var(0, H, "cmax")
    m.add_max_equality(cmax, list(end.values()))
    m.minimize(cmax)
    solver = cp_model.CpSolver()
    solver.parameters.num_workers = 1
    code = solver.solve(m)
    if code not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return solver.status_name(code), None, {}
    return (solver.status_name(code), solver.objective_value,
            {o: solver.value(v) for o, v in start.items()})


S = ft06()
longest_job = max(sum(d for _, d in job) for job in S.jobs)
for label, H in (("as drafted, horizon = longest job", longest_job),
                 ("after the 'fix', horizon = sum", horizon(S))):
    status, cmax, start = draft(S, H)
    print(f"{label} ({H}): {status}"
          + ("" if cmax is None else f", makespan {cmax:g}"))
    if cmax is not None:
        bad = check(S, start, cmax)
        print(f"  lower bound {lower_bound(S)}, known optimum 55, "
              f"checker: {len(bad)} violation(s)")
        for b in bad:
            print("   ", b)
