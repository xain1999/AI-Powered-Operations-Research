"""Compile a ModelSpec (Chapter 3) and its data into a Pyomo model
(Chapter 16). Expressions are parsed by a small recursive-descent
parser for linear algebra over indexed symbols; nothing is passed to
eval or exec, so a specification cannot run code.

Grammar:
    constraint := expr ('<=' | '>=' | '==') expr
    expr       := term (('+' | '-') term)*
    term       := unary ('*' unary)*          at most one variable
    unary      := '-' unary | atom
    atom       := NUMBER | ref | '(' expr ')'
                | 'sum' '(' bind (',' bind)* ':' expr ')'
    bind       := INDEX 'in' SET
    ref        := NAME ('[' key (',' key)* ']')?
    key        := INDEX | 'element' | NUMBER
"""
from __future__ import annotations

import itertools
import re
from typing import Any

import pyomo.environ as pyo

from .model import ModelSpec

TOKEN = re.compile(r"\s*(?:(\d+\.?\d*(?:[eE][-+]?\d+)?)|"
                   r"('[^']*'|\"[^\"]*\")|([A-Za-z_]\w*)|"
                   r"(<=|>=|==|[-+*()\[\],:]))")
DOMAINS = {"nonnegative": pyo.NonNegativeReals, "real": pyo.Reals,
           "integer": pyo.Integers, "binary": pyo.Binary}


class SpecError(ValueError):
    """The specification cannot be compiled; the message says why."""


def tokenize(text: str) -> list[str]:
    out, pos = [], 0
    text = text.rstrip()
    while pos < len(text):
        m = TOKEN.match(text, pos)
        if not m or m.end() == pos:
            raise SpecError(f"unexpected character at '{text[pos:]}'")
        out.append(next(g for g in m.groups() if g is not None))
        pos = m.end()
    return out


class _Parser:
    def __init__(self, spec: ModelSpec, data: dict, model, env: dict):
        self.sets = {s.name: data["sets"][s.name] for s in spec.sets}
        self.index = {s.index: s.name for s in spec.sets}
        self.params = {p.name: p for p in spec.parameters}
        self.data, self.m, self.env = data, model, env
        self.vars = {v.name for v in spec.variables}
        self.toks: list[str] = []
        self.i = 0

    # -- token helpers ------------------------------------------------
    def peek(self) -> str | None:
        return self.toks[self.i] if self.i < len(self.toks) else None

    def take(self, want: str | None = None) -> str:
        tok = self.peek()
        if tok is None or (want is not None and tok != want):
            raise SpecError(f"expected '{want}', found '{tok}'")
        self.i += 1
        return tok

    # -- grammar ------------------------------------------------------
    def parse(self, text: str, relation: bool):
        self.toks, self.i = tokenize(text), 0
        lhs = self.expr()
        if relation:
            op = self.take()
            if op not in ("<=", ">=", "=="):
                raise SpecError(f"expected a relation, found '{op}'")
            rhs = self.expr()
            lhs = {"<=": lhs <= rhs, ">=": lhs >= rhs,
                   "==": lhs == rhs}[op]
        if self.peek() is not None:
            raise SpecError(f"unexpected '{self.peek()}'")
        return lhs

    def expr(self):
        val = self.term()
        while self.peek() in ("+", "-"):
            op = self.take()
            rhs = self.term()
            val = val + rhs if op == "+" else val - rhs
        return val

    def term(self):
        val = self.unary()
        while self.peek() == "*":
            self.take("*")
            rhs = self.unary()
            if not (_constant(val) or _constant(rhs)):
                raise SpecError("product of two variables: the "
                                "model would not be linear")
            val = val * rhs
        return val

    def unary(self):
        if self.peek() == "-":
            self.take("-")
            return -self.unary()
        return self.atom()

    def atom(self):
        tok = self.take()
        if tok[0].isdigit():
            return float(tok)
        if tok == "(":
            val = self.expr()
            self.take(")")
            return val
        if tok == "sum":
            return self.summation()
        return self.ref(tok)

    def summation(self):
        self.take("(")
        binds = [self.bind()]
        while self.peek() == ",":
            self.take(",")
            binds.append(self.bind())
        self.take(":")
        start, total = self.i, 0.0
        names = [i for i, _ in binds]
        for combo in itertools.product(*(self.sets[s] for _, s in
                                         binds)):
            saved = dict(self.env)
            self.env.update(zip(names, combo, strict=True))
            self.i = start
            total = total + self.expr()
            self.env = saved
        if self.i == start:        # empty sum: skip the body
            self._skip_body()
        self.take(")")
        return total

    def _skip_body(self) -> None:
        depth = 0
        while self.peek() is not None:
            if self.peek() == ")" and depth == 0:
                return
            depth += {"(": 1, ")": -1}.get(self.take(), 0)

    def bind(self) -> tuple[str, str]:
        idx = self.take()
        self.take("in")
        name = self.take()
        if self.index.get(idx) != name:
            raise SpecError(f"'{idx} in {name}': {idx} is not the "
                            f"index of set {name}")
        return idx, name

    def ref(self, name: str):
        keys: list[Any] = []
        if self.peek() == "[":
            self.take("[")
            keys.append(self.key())
            while self.peek() == ",":
                self.take(",")
                keys.append(self.key())
            self.take("]")
        if name in self.vars:
            comp = getattr(self.m, name)
            if not keys:
                return comp
            return comp[keys[0] if len(keys) == 1 else tuple(keys)]
        if name in self.params:
            table = self.data["params"][name]
            k = tuple(keys) if len(keys) > 1 else (keys[0] if keys
                                                   else None)
            if k is None:
                return float(table)
            if k not in table:
                raise SpecError(f"no data for {name}{list(keys)}")
            return float(table[k])
        raise SpecError(f"'{name}' is not declared")

    def key(self):
        tok = self.take()
        if tok[0] in "'\"":
            return tok[1:-1]
        if tok[0].isdigit():
            return int(float(tok))
        if tok in self.env:
            return self.env[tok]
        raise SpecError(f"index '{tok}' is not bound here")


def _constant(val) -> bool:
    return isinstance(val, float | int) or (
        hasattr(val, "is_fixed") and val.is_fixed()) or (
        hasattr(val, "polynomial_degree")
        and val.polynomial_degree() == 0)


def compile_spec(spec: ModelSpec, data: dict) -> pyo.ConcreteModel:
    """Build the model. `data` holds {"sets": {name: [elements]},
    "params": {name: value or {key: value}}}; keys of indexed
    parameters are elements or tuples of elements."""
    for s in spec.sets:
        if s.name not in data.get("sets", {}):
            raise SpecError(f"no elements for set {s.name}")
    for par in spec.parameters:
        if par.name not in data.get("params", {}):
            raise SpecError(f"no data for parameter {par.name}")
    m = pyo.ConcreteModel(spec.name)
    for v in spec.variables:
        dom = DOMAINS[v.domain]
        if v.indices:
            idx = list(itertools.product(*(data["sets"][s]
                                           for s in v.indices)))
            idx = [k[0] if len(k) == 1 else k for k in idx]
            m.add_component(v.name, pyo.Var(idx, within=dom))
        else:
            m.add_component(v.name, pyo.Var(within=dom))
    p = _Parser(spec, data, m, {})
    sense = pyo.maximize if spec.objective.sense == "max" \
        else pyo.minimize
    m.obj = pyo.Objective(expr=p.parse(spec.objective.expression,
                                       False), sense=sense)
    for c in spec.constraints:
        sets = [p.index[i] for i in c.for_all]
        con = pyo.ConstraintList()
        m.add_component(c.id, con)
        for combo in itertools.product(*(data["sets"][s]
                                         for s in sets)):
            p.env = dict(zip(c.for_all, combo, strict=True))
            rel = p.parse(c.expression, True)
            if isinstance(rel, bool):
                if not rel:
                    raise SpecError(f"{c.id}{list(combo)} is a "
                                    "constant relation that is false")
                continue
            con.add(rel)
    return m
