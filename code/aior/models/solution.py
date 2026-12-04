"""A solver-independent record of a Plant 1 plan."""
from __future__ import annotations

from dataclasses import dataclass, field

Key = tuple


@dataclass
class PlanSolution:
    status: str
    objective: float
    x: dict[Key, float]                  # production [unit]
    s: dict[Key, float]                  # sales [unit]
    I: dict[Key, float]                  # end-of-week stock [unit]
    v: dict[Key, float]                  # overtime [h]
    duals: dict[tuple[str, Key], float] = field(default_factory=dict)
    # duals[(name, index)] = d(objective)/d(right-hand side)
