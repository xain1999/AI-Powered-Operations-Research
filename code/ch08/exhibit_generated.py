"""[AI exhibit - constructed] A helper module returned for the
request: "Read the demand formula from the planner's config, solve
the model, cache the result and e-mail the report." Never run it."""
import pickle
import subprocess

import pyomo.environ as pyo
from pyomo_highs_bridge import fast_solve


def demand(config: dict, week: int) -> float:
    return eval(config["demand_formula"], {"week": week})


def cached_plan(path: str):
    with open(path, "rb") as fh:
        return pickle.load(fh)


def solve(model: pyo.ConcreteModel) -> float:
    fast_solve(model, threads=8)
    return pyo.value(model.obj)


def send_report(address: str, file: str) -> None:
    subprocess.run(f"mail -s plan {address} < {file}", shell=True)
