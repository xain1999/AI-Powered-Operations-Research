"""Capacity planning under uncertain demand (Chapter 12): two-stage
stochastic program by sample average approximation (Pyomo + HiGHS),
an out-of-sample evaluator (SciPy + HiGHS, independent of Pyomo), and
a budgeted robust capacity model (Bertsimas and Sim)."""
from __future__ import annotations

import numpy as np
import pyomo.environ as pyo
from pyomo.contrib.appsi.solvers import Highs
from scipy.optimize import linprog
from scipy.sparse import block_diag, csr_array

from ..data.kestrelwood import CapacityData


def _solve(m: pyo.ConcreteModel) -> None:
    res = Highs().solve(m)
    if res.termination_condition.name != "optimal":
        raise RuntimeError(res.termination_condition.name)


def saa(C: CapacityData, xi: np.ndarray) -> tuple[dict, float]:
    """max -sum_r f_r K_r + (1/N) sum_s sum_p c_p x_ps
    s.t. x_ps <= xi_sp,  sum_p a_rp x_ps <= K_r,  K, x >= 0."""
    N, P, R = len(xi), C.products, C.resources
    m = pyo.ConcreteModel()
    m.S = pyo.RangeSet(0, N - 1)
    m.K = pyo.Var(R, within=pyo.NonNegativeReals)
    m.x = pyo.Var(P, m.S, within=pyo.NonNegativeReals)
    m.obj = pyo.Objective(sense=pyo.maximize, expr=(
        -sum(C.f[r] * m.K[r] for r in R)
        + sum(C.c[p] * m.x[p, s] for p in P for s in m.S) / N))
    m.dem = pyo.Constraint(P, m.S, rule=lambda m, p, s:
                           m.x[p, s] <= float(xi[s, P.index(p)]))
    m.cap = pyo.Constraint(R, m.S, rule=lambda m, r, s:
                           sum(C.a[r, p] * m.x[p, s] for p in P)
                           <= m.K[r])
    _solve(m)
    return {r: pyo.value(m.K[r]) for r in R}, pyo.value(m.obj)


def evaluate(C: CapacityData, K: dict, xi: np.ndarray,
             fill: bool = False):
    """Profit in each scenario for fixed capacity K: the second stage
    of every scenario solved as one block-diagonal LP. With fill=True
    also return the share of demand served in each scenario."""
    N, P, R = len(xi), C.products, C.resources
    A = csr_array([[C.a[r, p] for p in P] for r in R])
    c = np.tile([C.c[p] for p in P], N)
    res = linprog(-c, A_ub=block_diag([A] * N, format="csr"),
                  b_ub=np.tile([K[r] for r in R], N),
                  bounds=np.c_[np.zeros(N * len(P)), xi.ravel()],
                  method="highs")
    if res.status != 0:
        raise RuntimeError(res.message)
    sales = (c * res.x).reshape(N, len(P)).sum(axis=1)
    profit = sales - sum(C.f[r] * K[r] for r in R)
    if not fill:
        return profit
    served = res.x.reshape(N, len(P)).sum(axis=1)
    return profit, served / xi.sum(axis=1)


def mean_value(C: CapacityData) -> dict:
    """Capacity for the mean demand: the 'expected value' plan."""
    mu = np.array([[C.mu[p] for p in C.products]])
    return saa(C, mu)[0]


def wait_and_see(C: CapacityData, xi: np.ndarray) -> np.ndarray:
    """Profit with perfect information: buy exactly the capacity each
    scenario needs. Every product earns more than its capacity costs,
    so all demand is served."""
    margin = np.array([C.c[p] - sum(C.f[r] * C.a[r, p]
                                    for r in C.resources)
                       for p in C.products])
    assert (margin > 0).all()
    return xi @ margin


def robust(C: CapacityData, gamma: float, delta: dict) -> dict:
    """Least-cost capacity that serves all demand when each product's
    demand may rise from mu_p to mu_p + delta_p, for at most gamma
    products at once (Bertsimas-Sim counterpart, by LP duality)."""
    P, R = C.products, C.resources
    m = pyo.ConcreteModel()
    m.K = pyo.Var(R, within=pyo.NonNegativeReals)
    m.z = pyo.Var(R, within=pyo.NonNegativeReals)
    m.q = pyo.Var(R, P, within=pyo.NonNegativeReals)
    m.obj = pyo.Objective(expr=sum(C.f[r] * m.K[r] for r in R))
    m.cover = pyo.Constraint(R, rule=lambda m, r:
        sum(C.a[r, p] * C.mu[p] for p in P) + gamma * m.z[r]
        + sum(m.q[r, p] for p in P) <= m.K[r])
    m.dual = pyo.Constraint(R, P, rule=lambda m, r, p:
        m.z[r] + m.q[r, p] >= C.a[r, p] * delta[p])
    _solve(m)
    return {r: pyo.value(m.K[r]) for r in R}


def robust_closed_form(C: CapacityData, gamma: float,
                       delta: dict) -> dict:
    """Independent check: the worst case adds the floor(gamma) largest
    deviations a_rp delta_p, plus the fraction of the next one."""
    out = {}
    for r in C.resources:
        dev = [*sorted((C.a[r, p] * delta[p] for p in C.products),
                       reverse=True), 0.0]
        g = int(gamma)
        out[r] = (sum(C.a[r, p] * C.mu[p] for p in C.products)
                  + sum(dev[:g]) + (gamma - g) * dev[g])
    return out
