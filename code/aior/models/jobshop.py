"""Job-shop scheduling (Model 9.1): CP-SAT with interval variables,
and the disjunctive MILP of Manne (1960) in Pyomo with HiGHS."""
from __future__ import annotations

import time
from dataclasses import dataclass
from itertools import combinations

import pyomo.environ as pyo
from ortools.sat.python import cp_model
from pyomo.contrib.appsi.solvers import Highs

from ..data.kestrelwood import ShopData

Op = tuple[int, int]                     # (job, position in job)


@dataclass
class ShopResult:
    solver: str
    status: str
    makespan: float | None               # best schedule found
    bound: float                         # proven lower bound
    start: dict[Op, float]
    seconds: float


def horizon(S: ShopData) -> int:
    """A valid upper bound on the makespan: run everything in turn."""
    return sum(d for job in S.jobs for _, d in job)


def cp_sat(S: ShopData, time_limit: float = 30.0, workers: int = 1,
           seed: int = 0) -> ShopResult:
    m, H = cp_model.CpModel(), horizon(S)
    start: dict[Op, cp_model.IntVar] = {}
    end: dict[Op, cp_model.IntVar] = {}
    on_machine: dict[int, list[cp_model.IntervalVar]] = {}
    for j, job in enumerate(S.jobs):
        for k, (mach, d) in enumerate(job):
            s = m.new_int_var(0, H - d, f"s{j}_{k}")
            e = m.new_int_var(d, H, f"e{j}_{k}")
            iv = m.new_interval_var(s, d, e, f"o{j}_{k}")
            start[j, k], end[j, k] = s, e
            on_machine.setdefault(mach, []).append(iv)
        for k in range(len(job) - 1):                 # precedence
            m.add(start[j, k + 1] >= end[j, k])
    for ivs in on_machine.values():                   # one at a time
        m.add_no_overlap(ivs)
    cmax = m.new_int_var(0, H, "cmax")
    m.add_max_equality(cmax, [end[j, len(job) - 1]
                              for j, job in enumerate(S.jobs)])
    m.minimize(cmax)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_workers = workers
    solver.parameters.random_seed = seed
    t0 = time.perf_counter()
    code = solver.solve(m)
    sec = time.perf_counter() - t0
    found = code in (cp_model.OPTIMAL, cp_model.FEASIBLE)
    return ShopResult(
        "CP-SAT", solver.status_name(code),
        solver.objective_value if found else None,
        solver.best_objective_bound if found else 0.0,
        {o: solver.value(v) for o, v in start.items()} if found else {},
        sec)


def milp(S: ShopData, time_limit: float = 30.0) -> ShopResult:
    """Disjunctive formulation: for each pair of operations on the
    same machine, a binary y decides which goes first; M = horizon."""
    ops = [(j, k) for j, job in enumerate(S.jobs)
           for k in range(len(job))]
    dur = {(j, k): S.jobs[j][k][1] for j, k in ops}
    mach = {(j, k): S.jobs[j][k][0] for j, k in ops}
    pairs = [(a, b) for a, b in combinations(ops, 2)
             if mach[a] == mach[b]]
    M = horizon(S)
    m = pyo.ConcreteModel()
    m.s = pyo.Var(ops, bounds=(0, M))
    m.y = pyo.Var(range(len(pairs)), within=pyo.Binary)
    m.cmax = pyo.Var(bounds=(0, M))
    m.obj = pyo.Objective(expr=m.cmax)
    m.prec = pyo.Constraint(
        [o for o in ops if o[1] > 0], rule=lambda m, j, k:
        m.s[j, k] >= m.s[j, k - 1] + dur[j, k - 1])
    m.ab = pyo.Constraint(range(len(pairs)), rule=lambda m, i:
        m.s[pairs[i][1]] >= m.s[pairs[i][0]] + dur[pairs[i][0]]
        - M * (1 - m.y[i]))                       # y = 1: a before b
    m.ba = pyo.Constraint(range(len(pairs)), rule=lambda m, i:
        m.s[pairs[i][0]] >= m.s[pairs[i][1]] + dur[pairs[i][1]]
        - M * m.y[i])                             # y = 0: b before a
    m.last = pyo.Constraint(range(len(S.jobs)), rule=lambda m, j:
        m.cmax >= m.s[j, len(S.jobs[j]) - 1]
        + dur[j, len(S.jobs[j]) - 1])
    opt = Highs()
    opt.config.time_limit = time_limit
    opt.config.load_solution = False
    t0 = time.perf_counter()
    res = opt.solve(m)
    sec = time.perf_counter() - t0
    best = res.best_feasible_objective
    if best is not None:
        res.solution_loader.load_vars()
    return ShopResult(
        "HiGHS MILP", res.termination_condition.name, best,
        res.best_objective_bound,
        {o: pyo.value(m.s[o]) for o in ops} if best is not None
        else {}, sec)
