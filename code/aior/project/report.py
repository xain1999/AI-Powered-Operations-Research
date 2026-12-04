"""Chapter 21: the options put to management, a check of the plan
against forecast error, and the decision report with its lint."""
from __future__ import annotations

import hashlib
import re
import string
from dataclasses import dataclass, replace
from importlib.metadata import version
from pathlib import Path

import numpy as np

from ..agent.loop import ungrounded
from ..models import procure
from ..verify import procure_checks as pc
from .intake import ProcureData

TEMPLATE = Path(__file__).parents[2] / "templates" / \
    "procurement.v1.md"
RENT_M3, RENT_USD = 10.0, 60.0        # the bay next door, per week


@dataclass(frozen=True)
class Option:
    name: str
    cost: float                      # USD, as the checker computes it
    units: dict[str, float]          # by supplier
    short: float                     # unit, worst single lost S3 order
    violations: int
    orders: dict[tuple[str, str, int], float]


def option(D: ProcureData, name: str, **kw) -> Option:
    rep, P = procure.solve(D, **kw)
    if P is None or rep.objective is None:
        raise RuntimeError(f"{name}: {rep.status}")
    v = pc.check(D, P.orders, storage=kw.get("storage"))
    if abs(v.cost - rep.objective) > 1e-6 * max(1.0, v.cost):
        raise RuntimeError(f"{name}: model and checker disagree")
    units = {s: sum(q for (_i, u, _t), q in P.orders.items() if u == s)
             for s in D.suppliers}
    short = pc.exposure(D, P.orders, "S3")[0]
    return Option(name, v.cost, units, short, len(v.violations),
                  P.orders)


def options(D: ProcureData) -> list[Option]:
    return [option(D, "cheapest: S3 unrestricted"),
            option(D, "S3 at most 60% of units", max_share={"S3": 0.6}),
            option(D, "safe if one S3 delivery is lost",
                   protect=("S3",)),
            option(D, f"cheapest, {RENT_M3:.0f} m3 more storage",
                   storage=D.storage + RENT_M3)]


def forecast_error(D: ProcureData, orders, *, n: int = 500,
                   cv: float = 0.10, seed: int = 2026) -> dict:
    """The fixed plan against demand that differs from the forecast
    (each item-week independently, normal, coefficient of variation
    cv): share of scenarios that dip into safety stock, and that run
    out."""
    rng = np.random.default_rng(seed)
    dip = out = 0
    for _ in range(n):
        dem = {k: max(0.0, v * (1 + cv * rng.standard_normal()))
               for k, v in D.demand.items()}
        st = pc.check(replace(D, demand=dem), orders).stock
        low = min(st[i, t] - D.safety[i] for i in D.items
                  for t in D.weeks)
        dip += low < 0
        out += min(st.values()) < 0
    return {"n": n, "cv": cv, "seed": seed, "dip": dip / n,
            "out": out / n}


def facts(opts: list[Option], fe: dict) -> list[float]:
    base = opts[0].cost
    out = [fe["dip"] * 100, fe["out"] * 100, fe["cv"] * 100, fe["n"],
           RENT_M3, RENT_USD, RENT_USD * 13, 13.0, 34.0]
    for o in opts:
        out += [o.cost, o.cost - base, 100 * (o.cost - base) / base,
                o.short, *o.units.values(), 60.0]
    return out


def render(D: ProcureData, opts: list[Option], fe: dict) -> str:
    base = opts[0]
    rows = "\n".join(
        f"| {o.name} | {o.cost:,.0f} | "
        f"{'--' if o is base else f'{o.cost - base.cost:+,.0f}'} | "
        f"{o.units['S3']:,.0f} | {o.short:,.0f} |" for o in opts)
    gain = base.cost - opts[3].cost
    lines = "\n".join(
        f"| {t} | {s} | {i} | {q:,.0f} |"
        for (i, s, t), q in sorted(base.orders.items(),
                                   key=lambda x: (x[0][2], x[0][1])))
    h = hashlib.sha256(repr(D).encode()).hexdigest()[:12]
    return string.Template(TEMPLATE.read_text()).substitute(
        base=f"{base.cost:,.0f}", options=rows,
        protect=f"{opts[2].cost - base.cost:,.0f}",
        protect_pct=f"{100 * (opts[2].cost / base.cost - 1):.1f}",
        short=f"{base.short:,.0f}", short60=f"{opts[1].short:,.0f}",
        share=f"{opts[1].cost - base.cost:,.0f}",
        gain=f"{gain:,.0f}", rent=f"{RENT_USD * 13:,.0f}",
        dip=f"{fe['dip']:.0%}", out=f"{fe['out']:.0%}",
        cv=f"{fe['cv']:.0%}", n=fe["n"], orders=lines, data=h,
        highs=version("highspy"), pyomo=version("pyomo"),
        seed=fe["seed"])


CERTAIN = re.compile(r"\b(will|guarantee\w*|certainly|always|never|"
                     r"risk-free|no risk)\b", re.I)


def lint(text: str, known: list[float]) -> list[str]:
    issues = []
    bad = ungrounded(text, known)
    if bad:
        issues.append("numbers not in the analysis: " + ", ".join(bad))
    if "assum" not in text.lower():
        issues.append("no assumptions stated")
    words = sorted({w.lower() for w in CERTAIN.findall(text)})
    if words:
        issues.append("certainty words: " + ", ".join(words))
    return issues
