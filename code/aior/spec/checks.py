"""Checks that use the specification and the requirements, never
the assistant that wrote them."""
from __future__ import annotations

import re
from dataclasses import dataclass

from .model import ModelSpec

TOKEN = re.compile(r"""\s*('[^']*'|"[^"]*"|[A-Za-z_]\w*|\d+\.?\d*"""
                   r"""|<=|>=|==|\S)""")
KEYWORDS = {"sum", "in"}
CHECKS = ["declared symbols", "index arity", "index order",
          "free indices", "requirement coverage",
          "sourced constraints"]


@dataclass(frozen=True)
class Finding:
    level: str      # "error" or "warning"
    check: str      # one of CHECKS, or "schema"
    message: str


def _check_expr(spec: ModelSpec, where: str, expr: str,
                outer: set[str]) -> list[Finding]:
    """Walk the tokens once. Each sum(i in S, ...: body) opens a scope
    that closes at its matching parenthesis, so an index is bound only
    inside its own sum, and each binder's set is checked."""
    out: list[Finding] = []
    set_of = {s.index: s.name for s in spec.sets}
    decl = {p.name: p.indices for p in spec.parameters}
    decl |= {v.name: v.indices for v in spec.variables}
    known = set(set_of) | set(set_of.values()) | set(decl) | KEYWORDS
    toks = TOKEN.findall(expr)
    parens: list[set[str]] = []        # indices bound by each '('

    def err(check: str, msg: str) -> None:
        out.append(Finding("error", check, f"{where}: {msg}"))

    i = 0
    while i < len(toks):
        t = toks[i]
        if t == "sum" and toks[i + 1:i + 2] == ["("]:
            binds, i = set(), i + 2
            while i + 2 < len(toks) and toks[i + 1] == "in":
                idx, st = toks[i], toks[i + 2]
                if idx in set_of and set_of[idx] != st:
                    err("index order", f"'{idx}' is the index of "
                        f"{set_of[idx]} but ranges over {st}")
                binds.add(idx)
                i += 4 if toks[i + 3] == "," else 3
            parens.append(binds)
            i += 1                     # skip ':'
            continue
        if t == "(":
            parens.append(set())
        elif t == ")" and parens:
            parens.pop()
        elif t in decl and toks[i + 1:i + 2] == ["["]:
            j = toks.index("]", i)
            args: list[list[str]] = []     # one argument may be t-1
            cur: list[str] = []
            for a in [*toks[i + 2:j], ","]:
                if a == ",":
                    args.append(cur)
                    cur = []
                else:
                    cur.append(a)
            shown = ",".join("".join(a) for a in args)
            bound = outer.union(*parens)
            if len(args) != len(decl[t]):
                err("index arity", f"{t}[{shown}] needs "
                    f"{len(decl[t])} indices")
            else:
                for pos, (arg, want) in enumerate(zip(args, decl[t],
                                                      strict=True)):
                    for k in (a for a in arg if a in set_of):
                        if set_of[k] != want:
                            err("index order", f"{t}[{shown}] "
                                f"position {pos + 1} expects an index "
                                f"of {want}, got {k}")
                        if k not in bound:
                            err("free indices",
                                f"index '{k}' is unbound")
            i = j
        elif t[0].isalpha() and t not in known:
            err("declared symbols", f"'{t}' is not declared")
        i += 1
    return out


def check_spec(spec: ModelSpec,
               requirements: dict[str, str]) -> list[Finding]:
    found = _check_expr(spec, "objective",
                        spec.objective.expression, set())
    cited = set(spec.objective.requirements)
    for c in spec.constraints:
        found += _check_expr(spec, c.id, c.expression, set(c.for_all))
        cited |= set(c.requirements)
        if not c.requirements:
            found.append(Finding("error", "sourced constraints",
                                 f"{c.id} cites no requirement"))
    for rid in sorted(cited - set(requirements)):
        found.append(Finding("error", "sourced constraints",
                             f"cites unknown requirement {rid}"))
    for rid in sorted(set(requirements) - cited):
        found.append(Finding("error", "requirement coverage",
                             f"{rid} is not covered: "
                             f"{requirements[rid]}"))
    return found


def rubric(findings: list[Finding]) -> dict[str, str]:
    """PASS/FAIL per check, for reports and logs. A specification that
    fails its schema is not evaluated by the other checks."""
    if any(f.check == "schema" for f in findings):
        return {"schema": "FAIL"} | {c: "NOT RUN" for c in CHECKS}
    failed = {f.check for f in findings if f.level == "error"}
    return {"schema": "PASS"} | {
        c: ("FAIL" if c in failed else "PASS") for c in CHECKS}
