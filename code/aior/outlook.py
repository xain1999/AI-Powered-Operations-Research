"""Chapter 23: a first-order LP method checked like any other draft,
and the map of AI in optimization checked against the bibliography."""
from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from pathlib import Path

import highspy
import numpy as np
from pyomo.common.tee import capture_output


@dataclass(frozen=True)
class Transport:
    cost: np.ndarray       # USD/unit, sources x sinks
    supply: np.ndarray     # unit
    demand: np.ndarray     # unit


def transport(n: int, m: int, seed: int = 2026) -> Transport:
    """A random transportation problem with 10% spare supply."""
    rng = np.random.default_rng(seed)
    ps, pt = rng.uniform(0, 100, (n, 2)), rng.uniform(0, 100, (m, 2))
    cost = np.round(np.linalg.norm(ps[:, None] - pt[None], axis=2)
                    * 0.8 + 2, 2)
    demand = rng.integers(20, 120, m).astype(float)
    supply = rng.dirichlet(np.ones(n)) * demand.sum() * 1.1
    return Transport(cost, np.round(supply, 2), demand)


def solve(P: Transport, solver: str,
          tol: float | None = None) -> tuple[str, float, np.ndarray]:
    """min c.x  s.t.  row sums <= supply, column sums = demand, x >= 0,
    solved by HiGHS with solver 'simplex', 'ipm' or 'pdlp'."""
    n, m = P.cost.shape
    lp = highspy.HighsLp()
    lp.num_col_, lp.num_row_ = n * m, n + m
    lp.col_cost_ = P.cost.ravel()
    lp.col_lower_ = np.zeros(n * m)
    lp.col_upper_ = np.full(n * m, highspy.kHighsInf)
    lp.row_lower_ = np.concatenate([np.full(n, -highspy.kHighsInf),
                                    P.demand])
    lp.row_upper_ = np.concatenate([P.supply, P.demand])
    k = np.arange(n * m)
    lp.a_matrix_.format_ = highspy.MatrixFormat.kColwise
    lp.a_matrix_.start_ = np.arange(0, 2 * n * m + 1, 2)
    lp.a_matrix_.index_ = np.column_stack([k // m, n + k % m]).ravel()
    lp.a_matrix_.value_ = np.ones(2 * n * m)
    with capture_output(capture_fd=True):   # startup banner
        h = highspy.Highs()
    h.setOptionValue("output_flag", False)
    h.setOptionValue("solver", solver)
    if tol is not None:
        h.setOptionValue("pdlp_optimality_tolerance", tol)
    h.passModel(lp)
    h.run()
    x = np.array(h.getSolution().col_value).reshape(n, m)
    return h.modelStatusToString(h.getModelStatus()), \
        h.getInfo().objective_function_value, x


def residuals(P: Transport, x: np.ndarray) -> dict[str, float]:
    """Computed from x alone, in units: how far the plan breaks the
    constraints, and its cost at the given prices."""
    return {"supply": float(max(0.0, (x.sum(1) - P.supply).max())),
            "demand": float(np.abs(x.sum(0) - P.demand).max()),
            "negative": float(max(0.0, -x.min())),
            "cost": float((P.cost * x).sum())}


# ---- the map --------------------------------------------------------
LEVELS = ("established", "emerging", "speculative")


def bib_status(bib: str) -> dict[str, bool]:
    """Citation key -> whether the entry carries a 'verified' field."""
    out = {}
    for m in re.finditer(r"@\w+\{([^,]+),(.*?)\n\}", bib, re.S):
        out[m.group(1)] = "verified" in m.group(2)
    return out


def map_problems(path: Path, bib: str) -> list[str]:
    """Every entry of the map has a level, evidence backed by verified
    references, and (unless established) what would move it up."""
    known = bib_status(bib)
    out = []
    with open(path, newline="") as fh:
        for r in csv.DictReader(fh):
            if r["level"] not in LEVELS:
                out.append(f"{r['item']}: level {r['level']}")
            keys = [k for k in r["refs"].split() if k]
            if not keys and r["level"] != "speculative":
                out.append(f"{r['item']}: no reference")
            for k in keys:
                if not known.get(k):
                    out.append(f"{r['item']}: {k} not verified")
            if r["level"] != "established" and not r["would_move"]:
                out.append(f"{r['item']}: no test that would move it")
    return out
