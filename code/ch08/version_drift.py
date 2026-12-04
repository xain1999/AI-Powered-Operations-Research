"""Listing 8.3 -- version drift. The tiny instance of Section 4.7
written in the PuLP 3 style common in older tutorials, then in
the PuLP 4 style. Expected optimum: 2985 (solved by hand)."""
import textwrap

import pulp

from aior.repro import env_report


def legacy() -> float:
    """[AI exhibit - constructed] PuLP 3 style."""
    prob = pulp.LpProblem("tiny", pulp.LpMaximize)
    x = pulp.LpVariable("x", lowBound=0)
    s = pulp.LpVariable("s", lowBound=10, upBound=60)
    I = pulp.LpVariable("I", lowBound=10)
    v = pulp.LpVariable("v", lowBound=0, upBound=20)
    prob += 60 * s - 1.5 * I - 45 * v
    prob += 2 * x - v <= 100
    prob += x - s - I == -10
    prob.solve(pulp.PULP_CBC_CMD(msg=False))
    return pulp.value(prob.objective)


def current() -> float:
    """The same model in the PuLP 4 API."""
    prob = pulp.LpProblem("tiny", pulp.LpMaximize)
    x = prob.add_variable("x", lowBound=0)
    s = prob.add_variable("s", lowBound=10, upBound=60)
    I = prob.add_variable("I", lowBound=10)
    v = prob.add_variable("v", lowBound=0, upBound=20)
    prob += 60 * s - 1.5 * I - 45 * v
    prob += 2 * x - v <= 100
    prob += x - s - I == -10
    prob.solve(pulp.HiGHS(msg=False))
    return pulp.value(prob.objective)


env = env_report()
print("python", env["python"], " pulp", env["pulp"],
      " highspy", env["highspy"])
for f in (legacy, current):
    try:
        print(f"{f.__name__:8} objective {f():.1f}")
    except Exception as err:
        msg = f"{f.__name__:8} {type(err).__name__}: {err}"
        print(textwrap.fill(msg, 70, subsequent_indent=" " * 9))
print("pulp.PULP_CBC_CMD exists:", hasattr(pulp, "PULP_CBC_CMD"))
