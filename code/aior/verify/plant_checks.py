"""Independent checks of a Plant 1 plan. They use only the data, the
plan, and the dual derived by hand in Section 5.4, never the
modeling code that produced the plan."""
from __future__ import annotations

import math

from ..data.kestrelwood import PlantData
from ..models.solution import PlanSolution


def contribution(D: PlantData, sol: PlanSolution) -> float:
    """Objective (4.1) recomputed from its definition."""
    return sum(D.c[p] * sol.s[p, t] - D.h[p] * D.delta * sol.I[p, t]
               for p in D.c for t in D.weeks) \
        - sum(D.k[r] * sol.v[r, t] for r in D.o for t in D.weeks)


def feasibility(D: PlantData, sol: PlanSolution,
                tol: float = 1e-6) -> list[str]:
    """Every requirement R2-R9, checked directly. Stock is
    recomputed week by week from the starting stock. First, every
    decision value must be a finite number in its domain (>= 0)."""
    bad, T = [], D.weeks
    for name, vals in (("x", sol.x), ("s", sol.s), ("I", sol.I),
                       ("v", sol.v)):
        for k, val in vals.items():
            if not math.isfinite(val):
                bad.append(f"{name}{list(k)} is not finite")
            elif val < -tol:
                bad.append(f"{name}{list(k)} = {val:.2f} is negative")
    if bad:
        return bad
    for r in D.o:
        for t in T:
            used = sum(D.a[r, p] * sol.x[p, t] for p in D.c)
            if used > D.u[r, t] + sol.v[r, t] + tol:
                bad.append(f"capacity {r} week {t}: {used:.2f} h")
            if sol.v[r, t] > D.o[r] + tol or sol.v[r, t] < -tol:
                bad.append(f"overtime {r} week {t}: {sol.v[r, t]:.2f}")
    for p in D.c:
        stock = float(D.I0[p])
        for t in T:
            stock += sol.x[p, t] - sol.s[p, t]
            if abs(stock - sol.I[p, t]) > tol:
                bad.append(f"stock {p} week {t}: reported "
                           f"{sol.I[p, t]:.2f}, actual {stock:.2f}")
            if stock < -tol:
                bad.append(f"negative stock {p} week {t}")
            if not D.l[p, t] - tol <= sol.s[p, t] <= D.d[p, t] + tol:
                bad.append(f"sales {p} week {t}: {sol.s[p, t]:.2f}")
        if stock < D.I0[p] - tol:
            bad.append(f"end stock {p}: {stock:.2f} < {D.I0[p]}")
    for t in T:
        space = sum(D.b[p] * sol.I[p, t] for p in D.c)
        if space > D.W + tol:
            bad.append(f"space week {t}: {space:.2f} m2")
    if abs(contribution(D, sol) - sol.objective) > 1e-6 * max(
            1.0, abs(sol.objective)):
        bad.append("reported objective differs from recomputed one")
    return bad


def dual_certificate(D: PlantData, sol: PlanSolution) -> dict:
    """Dual feasibility, strong duality and complementary slackness
    for Model 4.1, using the dual derived in Section 5.4."""
    y = sol.duals
    P, R, T = list(D.c), list(D.o), D.weeks
    pi = {(r, t): y["cap", (r, t)] for r in R for t in T}
    mu = {(r, t): y["ot", (r, t)] for r in R for t in T}
    lam = {(p, t): y["bal", (p, t)] for p in P for t in T}
    alpha = {(p, t): y["ceil", (p, t)] for p in P for t in T}
    beta = {(p, t): y["contract", (p, t)] for p in P for t in T}
    gamma = {t: y["space", (t,)] for t in T}
    eps = {p: y["endstock", (p,)] for p in P}

    rc = {}                      # reduced cost of each variable
    for p in P:
        for t in T:
            rc["x", p, t] = -(sum(D.a[r, p] * pi[r, t] for r in R)
                              + lam[p, t])
            rc["s", p, t] = D.c[p] - (-lam[p, t] + alpha[p, t]
                                      + beta[p, t])
            nxt = lam[p, t + 1] if t < T[-1] else 0.0
            end = eps[p] if t == T[-1] else 0.0
            rc["I", p, t] = -D.h[p] * D.delta - (
                -lam[p, t] + nxt + D.b[p] * gamma[t] + end)
    for r in R:
        for t in T:
            rc["v", r, t] = -D.k[r] - (-pi[r, t] + mu[r, t])

    value = {("x", *k): v for k, v in sol.x.items()}
    value |= {("s", *k): v for k, v in sol.s.items()}
    value |= {("I", *k): v for k, v in sol.I.items()}
    value |= {("v", *k): v for k, v in sol.v.items()}

    sign_errors = sum(v < -1e-7 for d in (pi, mu, alpha, gamma)
                      for v in d.values())
    sign_errors += sum(v > 1e-7 for d in (beta, eps)
                       for v in d.values())
    dual_obj = (sum(pi[r, t] * D.u[r, t] + mu[r, t] * D.o[r]
                    for r in R for t in T)
                + sum(-lam[p, T[0]] * D.I0[p] + eps[p] * D.I0[p]
                      for p in P)
                + sum(alpha[p, t] * D.d[p, t] + beta[p, t] * D.l[p, t]
                      for p in P for t in T)
                + sum(gamma[t] * D.W for t in T))
    return {
        "max_dual_infeasibility": max(0.0, max(rc.values())),
        "dual_sign_errors": int(sign_errors),
        "primal_objective": contribution(D, sol),
        "dual_objective": dual_obj,
        "max_complementarity_violation": max(
            (abs(rc[k]) for k in rc if value[k] > 1e-7), default=0.0),
    }
