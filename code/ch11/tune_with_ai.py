"""Section 11.3 -- AI-proposed annealing parameters, validated by a
schema and compared on training and held-out instances. The model
replies are constructed (ScriptedClient); every number is computed."""
import json

import numpy as np
from pydantic import BaseModel, Field, ValidationError, model_validator

from aior.data.kestrelwood import delivery_cluster
from aior.llm import ScriptedClient
from aior.models import tsp
from aior.prompts import PromptTemplate

BUDGET = 100_000


class SAParams(BaseModel):
    t0: float = Field(gt=0, le=1000)
    t_end: float = Field(gt=0)
    moves: int = Field(ge=BUDGET, le=BUDGET)      # same effort for all
    rationale: str = ""

    @model_validator(mode="after")
    def cooling(self):
        if self.t_end >= self.t0:
            raise ValueError("t_end must be below t0")
        return self


REPLY = json.dumps([      # [AI exhibit - constructed]
    {"t0": 2, "t_end": 0.01, "moves": 100000, "rationale":
     "Nearest neighbor is already good, so start cool."},
    {"t0": 30, "t_end": 0.1, "moves": 100000, "rationale":
     "A hotter start escapes the nearest-neighbor structure."},
    {"t0": 1, "t_end": 0.001, "moves": 2000000, "rationale":
     "More moves always help."},
    {"t0": 0.05, "t_end": 0.5, "moves": 100000, "rationale":
     "Reverse annealing explores late."}])

T = PromptTemplate.load("prompts/propose_sa.v1.txt")
msgs = T.render(budget=BUDGET, problem="tour of 60 customers",
                current="t0=10, t_end=0.01: 2.50% on training")
reply = ScriptedClient([REPLY]).chat(msgs)
valid = [SAParams(t0=10, t_end=0.01, moves=BUDGET,
                  rationale="baseline")]
for item in json.loads(reply.text):
    try:
        valid.append(SAParams(**item))
    except ValidationError as err:
        print(f"rejected t0={item['t0']}, t_end={item['t_end']}, "
              f"moves={item['moves']}: "
              f"{err.errors()[0]['msg'][:48]}")


def mean_gap(p: SAParams, seeds) -> float:
    gaps = []
    for s in seeds:
        C = delivery_cluster(seed=s, n=60)
        opt = tsp.exact(C.D)[0]
        start = tsp.nearest_neighbor(C.D)
        for r in range(3):                       # three runs each
            t = tsp.anneal(C.D, start, np.random.default_rng(r),
                           p.moves, p.t0, p.t_end)
            gaps.append(tsp.length(C.D, t) / opt - 1)
    return 100 * float(np.mean(gaps))


print(f"{'setting':22} {'train (3 inst.)':>16} {'test (5 inst.)':>15}")
for p in valid:
    print(f"t0={p.t0:<5g} t_end={p.t_end:<7g}"
          f" {mean_gap(p, (101, 102, 103)):15.2f}%"
          f" {mean_gap(p, (201, 202, 203, 204, 205)):14.2f}%")
