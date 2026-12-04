"""Chapter 22: the release record of a model, and the rules that must
hold before anyone signs it off."""
from __future__ import annotations

from dataclasses import dataclass, field

REQUIRED = ("data validation", "independent checker",
            "known solution or bound", "tests")


@dataclass(frozen=True)
class Check:
    name: str
    passed: bool
    evidence: str                  # file or command that reproduces it


@dataclass(frozen=True)
class Release:
    model: str
    version: str
    data_hash: str
    author: str                    # a role, not a person's name
    approver: str
    checks: tuple[Check, ...]
    ai_drafted: tuple[str, ...]    # artifacts an assistant drafted
    ai_checked: dict[str, str] = field(default_factory=dict)
    limitations: tuple[str, ...] = ()


def blockers(R: Release) -> list[str]:
    """Empty when the release may be signed; otherwise why not."""
    out = []
    names = {c.name for c in R.checks}
    out += [f"missing check: {n}" for n in REQUIRED if n not in names]
    out += [f"failed check: {c.name}" for c in R.checks if not c.passed]
    out += [f"no evidence for: {c.name}" for c in R.checks
            if not c.evidence]
    if not R.approver or R.approver == R.author:
        out.append("approver must be someone other than the author")
    out += [f"AI-drafted '{a}' has no check named"
            for a in R.ai_drafted if a not in R.ai_checked]
    out += [f"check '{c}' for '{a}' was not run"
            for a, c in R.ai_checked.items() if c not in names]
    if not R.limitations:
        out.append("no limitations stated")
    if len(R.data_hash) < 12:
        out.append("data not identified")
    return out
