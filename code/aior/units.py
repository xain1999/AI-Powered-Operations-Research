"""Units as products of base symbols with integer exponents, so that
h/unit * unit/week == h/week. Used for dimensional analysis."""
from __future__ import annotations

import re
from collections import Counter

_TOKEN = re.compile(r"\s*([A-Za-z_][\w]*|\d+|[*/^()])")
_ALIAS = {"units": "unit", "hours": "h", "hour": "h",
          "weeks": "week", "m^2": "m2"}


class Unit:
    def __init__(self, powers: dict[str, int] | None = None) -> None:
        self.powers = {k: v for k, v in (powers or {}).items() if v}

    def __mul__(self, other: Unit) -> Unit:
        c = Counter(self.powers)
        c.update(other.powers)
        return Unit(dict(c))

    def __truediv__(self, other: Unit) -> Unit:
        return self * Unit({k: -v for k, v in other.powers.items()})

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Unit) and self.powers == other.powers

    def __repr__(self) -> str:
        if not self.powers:
            return "1"
        up = [k if v == 1 else f"{k}^{v}"
              for k, v in sorted(self.powers.items()) if v > 0]
        down = [k if v == -1 else f"{k}^{-v}"
                for k, v in sorted(self.powers.items()) if v < 0]
        num = "*".join(up) or "1"
        return num + ("/" + "*".join(down) if down else "")


def parse_unit(text: str) -> Unit:
    """Parse strings such as 'USD/(unit*week)' or 'h/week'."""
    text = text.strip()
    for long, short in _ALIAS.items():
        text = re.sub(rf"\b{re.escape(long)}\b", short, text)
    tokens = _TOKEN.findall(text)
    pos = 0

    def factor() -> Unit:
        nonlocal pos
        tok = tokens[pos]
        pos += 1
        if tok == "(":
            u = product()
            pos += 1                      # skip ")"
        elif tok == "1":
            u = Unit()
        else:
            u = Unit({tok: 1})
        if pos < len(tokens) and tokens[pos] == "^":
            n = int(tokens[pos + 1])
            pos += 2
            u = Unit({k: v * n for k, v in u.powers.items()})
        return u

    def product() -> Unit:
        nonlocal pos
        u = factor()
        while pos < len(tokens) and tokens[pos] in "*/":
            op = tokens[pos]
            pos += 1
            u = u * factor() if op == "*" else u / factor()
        return u

    return product() if tokens else Unit()
