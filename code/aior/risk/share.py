"""Chapter 22: share a planning model with an outside AI service
without its names or absolute values. Products and resources are
renamed, quantities scaled by beta, hours by gamma and money by
alpha; the LP is the same problem, and its solution maps back.
Ratios (relative margins, relative capacities) are NOT hidden."""
from __future__ import annotations

import hashlib
import hmac
import json
import re
from dataclasses import dataclass, replace

from ..data.kestrelwood import PlantData
from ..models.solution import PlanSolution


@dataclass(frozen=True)
class Key:
    alpha: float                    # money scale
    beta: float                     # quantity scale (unit, m2)
    gamma: float                    # hours per unit scale
    names: dict[str, str]           # real -> shared


def make_key(secret: bytes, D: PlantData) -> Key:
    def draw(tag: str, lo: float, hi: float) -> float:
        h = hmac.new(secret, tag.encode(), hashlib.sha256).digest()
        return lo + (hi - lo) * int.from_bytes(h[:8], "big") / 2**64
    prods = sorted(D.c, key=lambda p: hmac.new(
        secret, p.encode(), hashlib.sha256).digest())
    res = sorted(D.o, key=lambda r: hmac.new(
        secret, r.encode(), hashlib.sha256).digest())
    names = {p: f"P{n}" for n, p in enumerate(prods, 1)}
    names |= {r: f"R{n}" for n, r in enumerate(res, 1)}
    return Key(round(draw("alpha", 0.3, 3.0), 6),
               round(draw("beta", 0.3, 3.0), 6),
               round(draw("gamma", 0.3, 3.0), 6), names)


def obfuscate(D: PlantData, K: Key) -> PlantData:
    a, b, g, n = K.alpha, K.beta, K.gamma, K.names
    one = {p: n[p] for p in D.c} | {r: n[r] for r in D.o}
    return replace(
        D,
        c={one[p]: a * v for p, v in D.c.items()},     # USD/unit
        h={one[p]: a * v for p, v in D.h.items()},     # USD/(unit*wk)
        k={one[r]: a / g * v for r, v in D.k.items()},  # USD/h
        b={one[p]: v for p, v in D.b.items()},         # m2/unit
        a={(one[r], one[p]): g * v
           for (r, p), v in D.a.items()},              # h/unit
        u={(one[r], t): g * b * v for (r, t), v in D.u.items()},
        o={one[r]: g * b * v for r, v in D.o.items()},  # h
        # PlantData declares whole units; scaled ones are fractional,
        # which the LP accepts
        d={(one[p], t): b * v                      # type: ignore[misc]
           for (p, t), v in D.d.items()},
        l={(one[p], t): b * v                      # type: ignore[misc]
           for (p, t), v in D.l.items()},
        I0={one[p]: b * v                          # type: ignore[misc]
            for p, v in D.I0.items()},
        W=b * D.W)


def restore(S: PlanSolution, K: Key) -> PlanSolution:
    back = {v: k for k, v in K.names.items()}
    a, b, g = K.alpha, K.beta, K.gamma

    def q(d: dict, scale: float) -> dict:
        return {(back[k[0]], *k[1:]): v / scale for k, v in d.items()}

    # a dual is d(objective)/d(rhs): objective scales by a*b, a rhs in
    # hours by g*b, any other rhs by b
    per = {"cap": a / g, "ot": a / g}
    duals = {(nm, tuple(back.get(i, i) for i in idx)):
             v / per.get(nm, a) for (nm, idx), v in S.duals.items()}
    return replace(S, objective=S.objective / (a * b),
                   x=q(S.x, b), s=q(S.s, b), I=q(S.I, b),
                   v=q(S.v, g * b), duals=duals)


def payload(D: PlantData) -> str:
    """The data as they would be pasted into a prompt."""
    def rnd(d: dict) -> dict:
        return {k: float(f"{v:.9g}") for k, v in d.items()}

    def keys(d: dict) -> dict:
        return {"|".join(map(str, k)) if isinstance(k, tuple) else k: v
                for k, v in d.items()}
    return json.dumps({f: rnd(keys(getattr(D, f))) if isinstance(
        getattr(D, f), dict) else getattr(D, f)
        for f in ("weeks", "c", "h", "k", "b", "a", "u", "o", "d", "l",
                  "I0", "W")}, sort_keys=True)


@dataclass(frozen=True)
class Secrets:
    words: tuple[str, ...]          # names that must not appear
    values: tuple[float, ...]       # numbers that must not appear


def secrets_of(D: PlantData, words: list[str]) -> Secrets:
    """What must not leave: company and product words, and every
    money, capacity and space value of the real data."""
    vals = {*D.c.values(), *D.h.values(), *D.k.values(),
            *D.u.values(), *D.o.values(), D.W}
    return Secrets(tuple(words), tuple(sorted(vals)))


NUM = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?")


def leaks(text: str, S: Secrets) -> list[str]:
    """Secrets present in text. Numbers are compared as numbers, so
    40, 40.0 and 4e1 are the same value."""
    found = [w for w in S.words
             if re.search(rf"\b{re.escape(w)}", text, re.I)]
    nums = [float(x) for x in NUM.findall(text)]
    found += [f"{v:g}" for v in S.values
              if any(abs(x - v) <= 1e-9 * max(1.0, abs(v))
                     for x in nums)]
    return found
