"""Sensitivity analysis for linear Pyomo models (Chapter 15): shadow
prices with their ranges from HiGHS, and one-sided rates of change
measured by re-solving."""
from __future__ import annotations

import math
import os
import tempfile
from collections.abc import Callable
from dataclasses import dataclass

import highspy
import pyomo.environ as pyo
from pyomo.common.tee import capture_output

from .diagnose import _pyomo_name, solve


@dataclass
class RowRange:
    name: str
    activity: float     # value of the constraint's left-hand side
    dual: float         # shadow price reported by the solver
    lo: float           # right-hand side range over which the basis,
    hi: float           # and therefore the dual, stays the same


def ranging(m: pyo.ConcreteModel) -> dict[str, RowRange]:
    """Solve an LP with HiGHS and return every row's dual and the
    interval of its right-hand side within which the dual holds."""
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "model.lp")
        m.write(path, io_options={"symbolic_solver_labels": True})
        with capture_output(capture_fd=True):   # startup banner
            h = highspy.Highs()
        h.setOptionValue("output_flag", False)
        h.readModel(path)
        h.run()
        status = h.getModelStatus()
        if status != highspy.HighsModelStatus.kOptimal:
            raise RuntimeError(h.modelStatusToString(status))
        lp, sol = h.getLp(), h.getSolution()
        _, rng = h.getRanging()
    out = {}
    for i, raw in enumerate(lp.row_names_):
        name = _pyomo_name(raw)
        act = sol.row_value[i]
        lo = rng.row_bound_dn.value_[i]
        hi = rng.row_bound_up.value_[i]
        lo = -math.inf if lo <= -1e20 else lo
        hi = math.inf if hi >= 1e20 else hi
        out[name] = RowRange(name, act, sol.row_dual[i], lo, hi)
    return out


def rates(build: Callable[[float], pyo.ConcreteModel],
          step: float = 1.0) -> tuple[float, float]:
    """Left and right rates of change of the optimal value with
    respect to a parameter, by re-solving at -step, 0 and +step.
    `build(delta)` returns the model with the parameter moved by
    delta."""
    f = [solve(build(d)).objective for d in (-step, 0.0, step)]
    if any(v is None for v in f):
        raise RuntimeError("a perturbed model has no solution")
    lo, mid, hi = (float(v) for v in f)    # type: ignore[arg-type]
    return (mid - lo) / step, (hi - mid) / step
