"""Chapter 22: the failure modes of AI drafts met in this book, and the
check that caught each one. The exhibits are the book's constructed
Faulty Drafts: a teaching catalog, not a frequency estimate."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

MODES = {
    "M1": ("Omitted requirement",
           "a rule in the brief has no constraint"),
    "M2": ("Misread rule or timing",
           "a rule is modeled, but not the rule stated"),
    "M3": ("Sign, index or convention",
           "a direction, index order or sign convention is swapped"),
    "M4": ("Off by one", "a loop, slice or first period is wrong"),
    "M5": ("Invalid reformulation",
           "an equivalence is assumed that does not hold"),
    "M6": ("Units and dimensions", "a term has the wrong unit"),
    "M7": ("Overclaimed result",
           "a correct number is given a meaning it does not have"),
    "M8": ("Ungrounded number or claim",
           "a number or statement comes from no computation"),
    "M9": ("Code supply chain",
           "code that changes behavior or imports the unknown"),
}


@dataclass(frozen=True)
class Exhibit:
    label: str            # \label of the Faulty Draft in the book
    chapter: int
    modes: tuple[str, ...]
    caught_by: str


EXHIBITS = [
    Exhibit("fb:ch1-mix", 1, ("M1",), "requirement trace"),
    Exhibit("fb:ch2-sign", 2, ("M3",), "known-solution test"),
    Exhibit("fb:ch3-draft", 3, ("M1", "M3"),
            "structural checks (index use, requirement coverage)"),
    Exhibit("fb:ch4-obj", 4, ("M6",), "dimensional check"),
    Exhibit("fb:ch5-balance", 5, ("M4",), "independent feasibility "
            "checker"),
    Exhibit("fb:ch6-bigm", 6, ("M5",), "big-M derived from bounds"),
    Exhibit("fb:ch7-global", 7, ("M7",), "global solver and vertex "
            "enumeration"),
    Exhibit("fb:ch8-refactor", 8, ("M9",), "golden-master test"),
    Exhibit("fb:ch8-tol", 8, ("M9",), "property-based test"),
    Exhibit("fb:ch8-gen", 8, ("M9",), "import check against the lock "
            "file"),
    Exhibit("fb:ch9-cp", 9, ("M2", "M4"), "independent schedule "
            "checker"),
    Exhibit("fb:ch10-signs", 10, ("M3",), "flow balance in the data's "
            "convention"),
    Exhibit("fb:ch11-oropt", 11, ("M4",), "tour length recomputed "
            "independently"),
    Exhibit("fb:ch13-relu", 13, ("M5",), "trained model evaluated at "
            "the optimum"),
    Exhibit("fb:ch14-fix", 14, ("M1",), "requirement check (end "
            "stock)"),
    Exhibit("fb:ch15-shift", 15, ("M7",), "re-solve beyond the range"),
    Exhibit("fb:ch16-answer", 16, ("M8",), "grounding check"),
    Exhibit("fb:ch17-summary", 17, ("M8",), "summary lint"),
    Exhibit("fb:ch18-draft", 18, ("M2", "M5"), "independent checker"),
    Exhibit("fb:ch19-draft", 19, ("M2", "M7"), "route checker"),
    Exhibit("fb:ch20-window", 20, ("M2",), "roster checker"),
    Exhibit("fb:ch21-draft", 21, ("M1", "M2"), "independent checker"),
]


def by_mode() -> dict[str, list[Exhibit]]:
    out: dict[str, list[Exhibit]] = defaultdict(list)
    for e in EXHIBITS:
        for m in e.modes:
            out[m].append(e)
    return dict(out)


def objective_blind() -> list[Exhibit]:
    """Exhibits whose draft has the same objective value as the
    correct model, so a test of the objective alone passes them
    (Chapters 4, 10 and 20 show this in their outputs)."""
    same = {"fb:ch4-obj", "fb:ch10-signs", "fb:ch20-window"}
    return [e for e in EXHIBITS if e.label in same]
