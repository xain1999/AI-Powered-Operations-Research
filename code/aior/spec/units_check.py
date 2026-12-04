"""Dimensional analysis of a ModelSpec: every term added, subtracted
or compared must have the same unit, and the objective must have its
declared unit. Numbers are dimensionless."""
from __future__ import annotations

import re

from ..units import Unit, parse_unit
from .checks import Finding
from .model import ModelSpec

_TOK = re.compile(r"\s*(<=|>=|==|sum|[A-Za-z_]\w*|\d+(?:\.\d+)?"
                  r"|'[^']*'|[-+*/()\[\]:,])")


class UnitError(Exception):
    pass


def _units_of(spec: ModelSpec, expr: str) -> list[Unit]:
    """Units of each side of an expression (one side if no
    comparison). Raises UnitError on inconsistent addition."""
    unit = {p.name: parse_unit(p.unit) for p in spec.parameters}
    unit |= {v.name: parse_unit(v.unit) for v in spec.variables}
    toks, pos = _TOK.findall(expr), 0

    def peek() -> str:
        return toks[pos] if pos < len(toks) else ""

    def take() -> str:
        nonlocal pos
        pos += 1
        return toks[pos - 1]

    def atom() -> Unit:
        tok = take()
        if tok == "sum":                 # sum(i in S, j in T: body)
            take()                       # "("
            while take() != ":":
                pass
            u = additive()
            take()                       # ")"
            return u
        if tok == "(":
            u = additive()
            take()
            return u
        if tok == "-":
            return atom()
        if tok in unit:
            if peek() == "[":            # skip the index list
                depth = 0
                while True:
                    t = take()
                    depth += (t == "[") - (t == "]")
                    if depth == 0:
                        break
            return unit[tok]
        return Unit()                    # number

    def term() -> Unit:
        u = atom()
        while peek() in ("*", "/"):
            u = u * atom() if take() == "*" else u / atom()
        return u

    def additive() -> Unit:
        u = term()
        while peek() in ("+", "-"):
            take()
            v = term()
            if v != u:
                raise UnitError(f"adds {u} and {v}")
        return u

    sides = [additive()]
    while peek() in ("<=", ">=", "=="):
        take()
        sides.append(additive())
    return sides


def check_units(spec: ModelSpec) -> list[Finding]:
    found: list[Finding] = []
    items = [("objective", spec.objective.expression)]
    items += [(c.id, c.expression) for c in spec.constraints]
    for where, expr in items:
        try:
            sides = _units_of(spec, expr)
        except UnitError as err:
            found.append(Finding("error", "units", f"{where}: {err}"))
            continue
        if len(sides) > 1 and any(s != sides[0] for s in sides):
            found.append(Finding("error", "units",
                                 f"{where}: compares " +
                                 " with ".join(map(str, sides))))
        if where == "objective":
            want = parse_unit(spec.objective.unit)
            if sides[0] != want:
                found.append(Finding("error", "units",
                                     f"objective is {sides[0]}, "
                                     f"declared {want}"))
    return found
