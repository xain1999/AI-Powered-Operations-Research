"""A natural-language query interface with guardrails. The language
model only translates a question into one of a few typed intents;
code checks the intent, runs the model and writes the answer, so
every number in an answer comes from a solve."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    Field,
    TypeAdapter,
    ValidationError,
    model_validator,
)

from .. import sensitivity as sn
from ..agent.planning import DemandChange, Scenario
from ..data.kestrelwood import PlantData
from ..llm.base import LLMClient
from ..models import plant_pyomo as pp
from ..prompts import PromptTemplate
from .core import solve_view

PROMPT = PromptTemplate.load(Path(__file__).parents[2] / "prompts"
                             / "query_intent.v1.txt")
Week = Annotated[int, Field(ge=1, le=4)]


class WhatIf(BaseModel):
    kind: Literal["what_if"]
    product: Literal["B", "H", "F", "C", "all"] = "all"
    weeks: list[Week] = [1, 2, 3, 4]
    demand_factor: float = Field(default=1.0, ge=0.5, le=1.5)
    shift_weeks: list[Week] = []
    shift_cost: float | None = Field(default=None, ge=0.0, le=5000.0)

    @model_validator(mode="after")
    def priced(self) -> WhatIf:
        """A shift is never free by default (Chapter 16)."""
        if self.shift_weeks and self.shift_cost is None:
            raise ValueError("shift_cost is required with shift_weeks")
        return self


class Explain(BaseModel):
    kind: Literal["explain"]
    topic: Literal["bottleneck"]


class OutOfScope(BaseModel):
    kind: Literal["out_of_scope"]


Intent = Annotated[WhatIf | Explain | OutOfScope,
                   Field(discriminator="kind")]
INTENT: TypeAdapter[WhatIf | Explain | OutOfScope] = TypeAdapter(
    Intent)
SCOPE = ("what-if questions about demand (50% to 150%) and the "
         "second machining shift in weeks 1 to 4, and what limits "
         "production")


@dataclass(frozen=True)
class Reply:
    status: str             # "answered", "refused" or "rephrase"
    understood: str | None  # the intent, restated by code
    text: str


NAMES = {"B": "brackets", "H": "housings", "F": "flanges",
         "C": "couplings", "all": "all products"}


def restate(i: WhatIf) -> str:
    """The intent in words, written by code, so the planner can see
    what was understood before trusting the answer."""
    parts = []
    if i.demand_factor != 1.0:
        parts.append(f"demand for {NAMES[i.product]} x "
                     f"{i.demand_factor:g} in weeks "
                     f"{', '.join(map(str, i.weeks))}")
    if i.shift_weeks:
        parts.append(f"second shift in weeks "
                     f"{', '.join(map(str, i.shift_weeks))} at "
                     f"{i.shift_cost:,.0f} USD a week")
    return ", ".join(parts) or "the current plan, unchanged"


def ask(question: str, client: LLMClient, D: PlantData) -> Reply:
    msgs = PROMPT.render(question=question)
    raw = client.chat(msgs, json_schema=INTENT.json_schema()).text
    try:
        intent = INTENT.validate_json(raw)
    except ValidationError as e:
        why = "; ".join(f"{'.'.join(map(str, d['loc']))}: {d['msg']}"
                        for d in e.errors()[:2])
        return Reply("rephrase", None,
                     f"I could not turn this into a question I can "
                     f"answer ({why}). I can answer {SCOPE}.")
    if isinstance(intent, OutOfScope):
        return Reply("refused", None,
                     f"That is outside what this tool does. "
                     f"I can answer {SCOPE}.")
    if isinstance(intent, Explain):
        rng = sn.ranging(pp.build(D))
        tight = [r for k, r in rng.items()
                 if k.startswith("cap[") and r.dual > 1e-6]
        names = {"m": "machining", "a": "assembly", "f": "finishing"}
        busy = sorted({names[r.name[4]] for r in tight})
        lo, hi = min(r.dual for r in tight), max(r.dual for r in tight)
        room = min(r.hi - r.activity for r in tight)
        return Reply("answered", "what limits production",
                     f"Limiting resource: {', '.join(busy)}. An extra "
                     f"hour is worth {lo:.2f} to {hi:.2f} USD, but "
                     f"only for the first {room:.1f} extra hours in "
                     "one week with the others fixed. Beyond that, "
                     "ask a what-if question.")
    products: list[Literal["B", "H", "F", "C"]] = (
        ["B", "H", "F", "C"] if intent.product == "all"
        else [intent.product])
    sc = Scenario(demand_changes=[
        DemandChange(product=p, week=t, factor=intent.demand_factor)
        for p in products for t in intent.weeks
        if intent.demand_factor != 1.0],
        shift_weeks=intent.shift_weeks, shift_cost=intent.shift_cost)
    new, base = solve_view(D, sc), solve_view(D, Scenario())
    check = "verified" if new.verified else "NOT verified"
    diff = new.net - base.net
    return Reply("answered", restate(intent),
                 f"Net contribution {new.net:,.2f} USD against "
                 f"{base.net:,.2f} USD now, a change of {diff:+,.2f} "
                 f"USD. The plan is {check}.")
