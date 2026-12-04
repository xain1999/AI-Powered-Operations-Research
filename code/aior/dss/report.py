"""A recommendation report written by code from solves, and a check
of any summary text against the analysis."""
from __future__ import annotations

import hashlib
import re
import string
from dataclasses import dataclass
from importlib.metadata import version
from pathlib import Path

import numpy as np

from ..agent.loop import ungrounded
from ..agent.planning import Scenario
from ..data.kestrelwood import PlantData
from .core import PlanView, solve_view, uncertainty

TEMPLATE = Path(__file__).parents[2] / "templates" / \
    "recommendation.v1.md"


@dataclass(frozen=True)
class Analysis:
    title: str
    gain: float
    gains: np.ndarray            # over demand scenarios
    breakeven: float             # USD/week, planning case
    breakevens: np.ndarray
    view: PlanView               # the scenario's plan
    sc: Scenario
    cv: float
    seed: int


def analyze(D: PlantData, sc: Scenario, title: str, *, n: int = 200,
            cv: float = 0.10, seed: int = 2026) -> Analysis:
    view, base = solve_view(D, sc), solve_view(D, Scenario())
    gains = uncertainty(D, sc, n=n, cv=cv, seed=seed)
    k = len(sc.shift_weeks)
    gross = view.net - base.net + view.shift_cost
    return Analysis(title, view.net - base.net, gains, gross / k,
                    (gains + sc.cost_per_shift * k) / k, view, sc, cv,
                    seed)


def facts(a: Analysis) -> list[float]:
    """Every number the report states, for checking summaries."""
    g5, g95 = np.percentile(a.gains, [5, 95])
    b5, b95 = np.percentile(a.breakevens, [5, 95])
    return [a.gain, g5, g95, a.breakeven, b5, b95,
            a.sc.cost_per_shift, 100 * float(np.mean(a.gains < 0)),
            a.view.net, a.cv * 100, 90.0]   # 90% interval


def render(a: Analysis, D: PlantData) -> str:
    g5, g95 = np.percentile(a.gains, [5, 95])
    b5, b95 = np.percentile(a.breakevens, [5, 95])
    w = [str(t) for t in a.sc.shift_weeks]
    weeks = w[0] if len(w) == 1 else ", ".join(w[:-1]) + " and " + w[-1]
    if np.mean(a.gains > 0) >= 0.9:
        price = a.sc.cost_per_shift
        rec = (f"Run the second machining shift in weeks {weeks}, "
               f"if its cost of {price:,.0f} USD a week is "
               "confirmed. Decision owner: the production manager.")
    else:
        rec = (f"Do not run the second shift in weeks {weeks} on the "
               "present evidence.")
    use = a.view.use
    table = "\n".join(
        f"| week {t} | {use['m', t][0]:.0f} / {use['m', t][1]:.0f} h |"
        for t in D.weeks)
    assumptions = "\n".join(f"- {x}" for x in [
        "The shift adds 40 machining hours in each week it runs.",
        f"Its cost of {a.sc.cost_per_shift:,.0f} USD a week is an "
        "estimate that has not been confirmed.",
        "Demand varies around the forecast. Weeks and products vary "
        "independently.",
        "The plan is re-optimized each month for the demand that "
        "occurs."])
    data_hash = hashlib.sha256(repr(D).encode()).hexdigest()[:12]
    return string.Template(TEMPLATE.read_text()).substitute(
        title=a.title, recommendation=rec, gain=f"{a.gain:+,.2f}",
        cv=f"{a.cv:.0%}", gain_lo=f"{g5:+,.0f}", gain_hi=f"{g95:+,.0f}",
        n=len(a.gains), share_neg=f"{np.mean(a.gains < 0):.0%}",
        breakeven=f"{a.breakeven:,.0f}", be_lo=f"{b5:,.0f}",
        be_hi=f"{b95:,.0f}", assumptions=assumptions,
        table="| | used / available |\n|---|---|\n" + table,
        verified="yes" if a.view.verified else "NO",
        data_hash=data_hash, model="4.1 with shift option",
        highs=version("highspy"), pyomo=version("pyomo"),
        seed=a.seed)


RANGE = re.compile(r"\bbetween\b|\brange\b|\binterval\b|%\s+of\s+"
                   r"(?:the\s+)?(?:demand\s+)?scenarios", re.I)
CERTAIN = re.compile(r"\b(will|guarantee\w*|certainly|immediately)\b",
                     re.I)


def lint_summary(text: str, a: Analysis) -> list[str]:
    """Problems in a summary of the analysis."""
    issues = []
    bad = ungrounded(text, facts(a))
    if bad:
        issues.append("numbers not in the analysis: " + ", ".join(bad))
    if not RANGE.search(text):
        issues.append("no statement of uncertainty (no range)")
    if "assum" not in text.lower():
        issues.append("no assumptions stated")
    if re.search(r"\bprofit\b", text, re.I):
        issues.append("says profit, but the measure is contribution")
    words = sorted({w.lower() for w in CERTAIN.findall(text)})
    if words:
        issues.append("certainty words: " + ", ".join(words))
    return issues
