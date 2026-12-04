"""Diagnosing linear and mixed-integer Pyomo models (Chapter 14).
Each function works on any model with linear constraints and a linear
objective; none depends on how the model was built."""
from __future__ import annotations

import itertools
import os
import tempfile
from dataclasses import dataclass

import highspy
import pyomo.environ as pyo
from pyomo.common.tee import capture_output
from pyomo.contrib.appsi.solvers import Highs
from pyomo.repn import generate_standard_repn


@dataclass
class Report:
    status: str                  # the solver's termination condition
    objective: float | None      # best solution found, if any
    bound: float | None          # best proven bound
    gap: float | None            # |objective - bound| / max(1, |obj|)

    @property
    def optimal(self) -> bool:
        return self.status == "optimal"


def solve(m: pyo.ConcreteModel, time_limit: float | None = None,
          mip_gap: float | None = None) -> Report:
    """Solve with HiGHS and report what the solver proved, loading
    the best solution only if there is one."""
    opt = Highs()
    opt.config.load_solution = False
    if time_limit is not None:
        opt.config.time_limit = time_limit
    if mip_gap is not None:
        opt.config.mip_gap = mip_gap
    res = opt.solve(m)
    obj, bnd = res.best_feasible_objective, res.best_objective_bound
    if obj is not None:
        res.solution_loader.load_vars()
    gap = None
    if obj is not None and bnd is not None and abs(bnd) < 1e20:
        gap = abs(obj - bnd) / max(1.0, abs(obj))
    return Report(res.termination_condition.name, obj, bnd, gap)


@dataclass
class Stats:
    rows: int
    cols: int
    coef: tuple[float, float]    # smallest, largest |a_ij|
    rhs: tuple[float, float]     # smallest, largest nonzero |b_i|
    unused: list[str]            # variables in no active constraint


def statistics(m: pyo.ConcreteModel) -> Stats:
    """Size and coefficient ranges of the constraint matrix."""
    coef, rhs, used = [], [], set()
    rows = 0
    for c in m.component_data_objects(pyo.Constraint, active=True):
        rows += 1
        r = generate_standard_repn(c.body)
        for v, a in zip(r.linear_vars, r.linear_coefs, strict=True):
            used.add(id(v))
            if a != 0:
                coef.append(abs(a))
        for side in (c.lower, c.upper):
            if side is not None:
                b = abs(pyo.value(side) - r.constant)
                if b > 0:
                    rhs.append(b)
    vs = list(m.component_data_objects(pyo.Var))
    return Stats(rows, len(vs),
                 (min(coef), max(coef)) if coef else (0.0, 0.0),
                 (min(rhs), max(rhs)) if rhs else (0.0, 0.0),
                 [v.name for v in vs if id(v) not in used])


def _pyomo_name(lp_name: str) -> str:
    """'c_u_space(4)_' -> 'space[4]', 'I(B_4)' -> 'I[B,4]'."""
    n = lp_name
    if n[:4] in ("c_u_", "c_l_", "c_e_", "r_u_", "r_l_"):
        n = n[4:].rstrip("_")
    if "(" in n:
        head, idx = n.split("(", 1)
        n = head + "[" + idx.rstrip(")").replace("_", ",") + "]"
    return n


def iis(m: pyo.ConcreteModel) -> list[str]:
    """An irreducible infeasible subsystem of the LP relaxation,
    computed by HiGHS: constraints, then variable bounds."""
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "model.lp")
        m.write(path, io_options={"symbolic_solver_labels": True})
        with capture_output(capture_fd=True):   # startup banner
            h = highspy.Highs()
        h.setOptionValue("output_flag", False)
        h.setOptionValue("iis_strategy",
                         int(highspy.IisStrategy.kIisStrategyIrreducible))
        h.readModel(path)
        _, found = h.getIis()
        lp = h.getLp()
    rows = [_pyomo_name(lp.row_names_[i]) for i in found.row_index_]
    free = int(highspy.IisBoundStatus.kIisBoundStatusFree)
    cols = [f"bound of {_pyomo_name(lp.col_names_[j])}"
            for j, b in zip(found.col_index_, found.col_bound_,
                            strict=True) if int(b) != free]
    return rows + cols


def elastic(m: pyo.ConcreteModel, weight=None, tol: float = 1e-7
            ) -> dict[str, float]:
    """Smallest weighted violation that makes the model feasible.
    Every constraint gets nonnegative slacks; variable bounds are
    kept. Returns {constraint: signed violation} for nonzero ones."""
    r = m.clone()
    for o in r.component_data_objects(pyo.Objective, active=True):
        o.deactivate()
    cons = list(r.component_data_objects(pyo.Constraint, active=True))
    r.el = pyo.VarList(domain=pyo.NonNegativeReals)
    r.elc = pyo.ConstraintList()
    slack = []
    for c in cons:
        lo, up = c.lower, c.upper
        lo = None if lo is None else pyo.value(lo)
        up = None if up is None else pyo.value(up)
        w = 1.0 if weight is None else weight(c)
        c.deactivate()
        if lo is not None:                 # body + s >= lo
            s = r.el.add()
            r.elc.add(c.body + s >= lo)
            slack.append((c.name, s, w, -1.0))
        if up is not None:                 # body - s <= up
            s = r.el.add()
            r.elc.add(c.body - s <= up)
            slack.append((c.name, s, w, 1.0))
    r.elobj = pyo.Objective(expr=sum(w * s for _, s, w, _ in slack))
    rep = solve(r)
    if rep.objective is None:
        raise RuntimeError(f"elastic model not solved: {rep.status}")
    out: dict[str, float] = {}
    for name, s, _, sign in slack:
        if pyo.value(s) > tol:
            out[name] = out.get(name, 0.0) + sign * pyo.value(s)
    return out


def unbounded_directions(m: pyo.ConcreteModel, box: float = 1e6
                         ) -> list[str]:
    """Give every variable without a bound the artificial bound
    `box`, solve, and list the variables that end at it."""
    r = m.clone()
    boxed = []
    for v in r.component_data_objects(pyo.Var):
        if v.lb is None:
            v.setlb(-box)
            boxed.append(v)
        if v.ub is None:
            v.setub(box)
            boxed.append(v)
    rep = solve(r)
    if rep.objective is None:
        raise RuntimeError(f"boxed model not solved: {rep.status}")
    return sorted({v.name for v in boxed
                   if abs(pyo.value(v)) >= box * (1 - 1e-9)})


def integrality(m: pyo.ConcreteModel, tol: float = 1e-9
                ) -> list[tuple[str, float]]:
    """Integer variables whose value is not integral to within tol,
    a much tighter test than the solver's own tolerance."""
    return [(v.name, pyo.value(v))
            for v in m.component_data_objects(pyo.Var)
            if not v.is_continuous() and v.value is not None
            and abs(v.value - round(v.value)) > tol]


def missing_keys(table: dict, *sets) -> list[tuple]:
    """Index combinations of the given sets absent from a table."""
    return [k for k in itertools.product(*sets) if k not in table]
