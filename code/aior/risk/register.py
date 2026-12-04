"""Chapter 22: the team's risk register, checked: every failure mode
of the catalog has a control, and every control names a check that
exists in the repository."""
from __future__ import annotations

import csv
from pathlib import Path

from .catalog import MODES

LEVEL = {"low": 1, "medium": 2, "high": 3}


def load(path: Path) -> list[dict]:
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def problems(rows: list[dict], root: Path) -> list[str]:
    out = []
    covered = {r["mode"] for r in rows if r["mode"]}
    out += [f"failure mode {m} ({MODES[m][0]}) has no control"
            for m in MODES if m not in covered]
    for r in rows:
        if r["mode"] and r["mode"] not in MODES:
            out.append(f"{r['id']}: unknown mode {r['mode']}")
        for f in ("likelihood", "impact"):
            if r[f] not in LEVEL:
                out.append(f"{r['id']}: {f} '{r[f]}'")
        if not (root / r["check"]).exists():
            out.append(f"{r['id']}: check {r['check']} not found")
        if not r["owner"] or not r["control"]:
            out.append(f"{r['id']}: no owner or control")
    return out


def ranked(rows: list[dict]) -> list[dict]:
    """Highest likelihood x impact first."""
    return sorted(rows, key=lambda r: (-LEVEL[r["likelihood"]]
                                       * LEVEL[r["impact"]], r["id"]))
