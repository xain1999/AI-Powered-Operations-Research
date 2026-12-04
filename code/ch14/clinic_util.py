"""Helper shared by the Chapter 14 scripts."""
import pyomo.environ as pyo

from aior import diagnose as dg
from aior.models.solution import PlanSolution


def plan_of(m: pyo.ConcreteModel, rep: dg.Report) -> PlanSolution:
    val = pyo.value
    return PlanSolution(
        rep.status, float(rep.objective or 0.0),
        {k: val(v) for k, v in m.x.items()},
        {k: val(v) for k, v in m.s.items()},
        {k: val(v) for k, v in m.I.items()},
        {k: val(v) for k, v in m.v.items()})
