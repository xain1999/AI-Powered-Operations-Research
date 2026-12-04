"""Planning tools for the Kestrelwood agent: solve a scenario of
Model 4.1, compare two plans, read order notes, publish a plan.
Every solved plan is verified by the independent checker before the
agent sees it; only verified plans can be published."""
from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import Literal

import pyomo.environ as pyo
from pydantic import BaseModel, Field, field_validator, model_validator

from .. import diagnose as dg
from ..data.kestrelwood import PlantData
from ..models import plant_pyomo as pp
from ..models.solution import PlanSolution
from ..verify import plant_checks
from .tools import Tool, ToolError

SHIFT_HOURS = 40.0                  # machining hours per shift-week


class DemandChange(BaseModel):
    product: Literal["B", "H", "F", "C"]
    week: int = Field(ge=1, le=4)
    factor: float = Field(ge=0.5, le=2.0,
                          description="1.2 means 20% more demand")


class Scenario(BaseModel):
    demand_changes: list[DemandChange] = []
    shift_weeks: list[int] = Field(default=[], max_length=4)
    shift_cost: float | None = Field(
        default=None, ge=0.0, le=5000.0,
        description="USD per shift-week, required with shift_weeks")

    @field_validator("shift_weeks")
    @classmethod
    def weeks_ok(cls, v: list[int]) -> list[int]:
        if len(set(v)) != len(v) or not all(1 <= t <= 4 for t in v):
            raise ValueError("weeks must be distinct, from 1 to 4")
        return sorted(v)

    @model_validator(mode="after")
    def priced(self) -> Scenario:
        """A shift is never free by default: if weeks are chosen, the
        price must be given."""
        if self.shift_weeks and self.shift_cost is None:
            raise ValueError("shift_cost is required with shift_weeks")
        return self

    @property
    def cost_per_shift(self) -> float:
        return self.shift_cost or 0.0


class PlanPair(BaseModel):
    first: str
    second: str


class PlanRef(BaseModel):
    plan_id: str


class NoArgs(BaseModel):
    pass


class Planning:
    def __init__(self, D: PlantData, orders: list[dict],
                 outbox: str | Path) -> None:
        self.D, self.orders, self.outbox = D, orders, Path(outbox)
        self.plans: dict[str, dict] = {}

    def solve(self, sc: BaseModel) -> dict:
        assert isinstance(sc, Scenario)
        d = {k: float(x) for k, x in self.D.d.items()}
        for ch in sc.demand_changes:
            d[ch.product, ch.week] *= ch.factor
        u = dict(self.D.u)
        for t in sc.shift_weeks:
            u["m", t] += SHIFT_HOURS
        D2 = replace(self.D, d=d, u=u)  # type: ignore[arg-type]
        m = pp.build(D2)
        rep = dg.solve(m)
        if not rep.optimal:
            raise ToolError(f"solver status {rep.status}")
        v = pyo.value
        plan = PlanSolution(rep.status, float(rep.objective or 0.0),
                            {k: v(x) for k, x in m.x.items()},
                            {k: v(x) for k, x in m.s.items()},
                            {k: v(x) for k, x in m.I.items()},
                            {k: v(x) for k, x in m.v.items()})
        bad = plant_checks.feasibility(D2, plan)     # independent
        cost = sc.cost_per_shift * len(sc.shift_weeks)
        pid = f"P{len(self.plans) + 1}"
        out = {"plan_id": pid, "status": rep.status,
               "verified": not bad, "violations": len(bad),
               "contribution": round(plan.objective, 2),
               "shift_cost_total": round(cost, 2),
               "net_contribution": round(plan.objective - cost, 2),
               "units_sold": {p: round(sum(plan.s[p, t]
                                           for t in D2.weeks), 1)
                              for p in sorted(D2.c)}}
        self.plans[pid] = {**out, "scenario": sc.model_dump()}
        return out

    def compare(self, pair: BaseModel) -> dict:
        assert isinstance(pair, PlanPair)
        for pid in (pair.first, pair.second):
            if pid not in self.plans:
                raise ToolError(f"unknown plan {pid}")
        a, b = self.plans[pair.first], self.plans[pair.second]
        return {"first": pair.first, "second": pair.second,
                "net_difference": round(b["net_contribution"]
                                        - a["net_contribution"], 2),
                "contribution_difference": round(
                    b["contribution"] - a["contribution"], 2)}

    def read_orders(self, _: BaseModel) -> dict:
        return {"orders": self.orders}

    def publish(self, ref: BaseModel) -> dict:
        assert isinstance(ref, PlanRef)
        plan = self.plans.get(ref.plan_id)
        if plan is None:
            raise ToolError(f"unknown plan {ref.plan_id}")
        if not plan["verified"]:
            raise ToolError("only verified plans can be published")
        with self.outbox.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(plan) + "\n")
        return {"published": ref.plan_id}

    def tools(self) -> list[Tool]:
        return [
            Tool("solve_plan", "Solve the monthly plan for a scenario "
                 "and verify it. Returns a plan_id.", Scenario,
                 self.solve),
            Tool("compare_plans", "Differences between two solved "
                 "plans (second minus first).", PlanPair,
                 self.compare),
            Tool("read_orders", "Recent order notes from the sales "
                 "system.", NoArgs, self.read_orders),
            Tool("publish_plan", "Send a verified plan to the shop "
                 "floor.", PlanRef, self.publish, needs_approval=True),
        ]
