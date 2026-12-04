"""Independent checks for Chapter 21. The plan is judged from the
orders alone: prices come from the price lists, stock is simulated
week by week with the stated lead times. Nothing is taken from the
model."""
from __future__ import annotations

from dataclasses import dataclass
from itertools import product

from ..project.intake import ProcureData

TOL = 1e-6


@dataclass(frozen=True)
class Verdict:
    violations: list[str]
    buy: float               # USD, at list prices for each quantity
    fixed: float             # USD, one charge per supplier-week used
    holding: float           # USD, on end-of-week stock
    stock: dict[tuple[str, int], float]

    @property
    def cost(self) -> float:
        return self.buy + self.fixed + self.holding


def price(D: ProcureData, s: str, i: str, qty: float) -> float:
    """All-units discount: the whole quantity at the price of the
    highest break it reaches."""
    return [p for b, p in D.tiers[s, i] if qty >= b - TOL][-1]


def check(D: ProcureData, orders: dict[tuple[str, str, int], float],
          storage: float | None = None) -> Verdict:
    bad: list[str] = []
    T = len(D.weeks)
    buy = fixed = holding = 0.0
    used = {(s, t) for (_i, s, t), q in orders.items() if q > TOL}
    for (i, s, t), q in orders.items():
        if q < -TOL:
            bad.append(f"negative order {i} {s} week {t}")
        if t + D.lead[s] > T:
            bad.append(f"late {i} {s} week {t}: arrives after the "
                       "horizon")
        if q > TOL:
            buy += q * price(D, s, i, q)
    for s, t in used:
        fixed += D.order_cost[s]
        load = sum(q for (_i, u, w), q in orders.items()
                   if u == s and w == t)
        if load > D.cap[s] + TOL:
            bad.append(f"capacity {s} week {t}: {load:,.0f} > "
                       f"{D.cap[s]:,.0f}")
    stock: dict[tuple[str, int], float] = {}
    V = D.storage if storage is None else storage
    for t in D.weeks:
        for i in D.items:
            prev = D.start[i] if t == 1 else stock[i, t - 1]
            come = sum(q for (j, s, w), q in orders.items()
                       if j == i and w + D.lead[s] == t)
            stock[i, t] = prev + D.transit.get((i, t), 0.0) + come \
                - D.demand[i, t]
            holding += D.hold[i] * max(stock[i, t], 0.0)
            if stock[i, t] < D.safety[i] - TOL:
                bad.append(f"stock {i} week {t}: {stock[i, t]:,.0f} "
                           f"< safety {D.safety[i]:,.0f}")
        vol = sum(D.volume[i] * stock[i, t] for i in D.items)
        if vol > V + TOL:
            bad.append(f"storage week {t}: {vol:.2f} > {V:.2f} m3")
    return Verdict(bad, buy, fixed, holding, stock)


def dp_optimum(D: ProcureData, qmax: int) -> float:
    """Exact optimum for a one-item instance by dynamic programming
    over integer stock levels (the idea of Wagner and Whitin, 1958).
    An order from s in week t arrives in week t + lead[s], so each
    arrival week fixes one order week per supplier and the stock is
    the only state. Quantities 0..qmax per order."""
    (i,) = D.items
    top = int(D.storage / D.volume[i] + TOL)
    best = {int(D.start[i]): 0.0}
    for t in D.weeks:
        srcs = [s for s in D.suppliers if 1 <= t - D.lead[s]]
        nxt: dict[int, float] = {}
        for qs in product(range(qmax + 1), repeat=len(srcs)):
            pairs = list(zip(qs, srcs, strict=True))
            if any(q > D.cap[s] for q, s in pairs):
                continue
            pay = sum(D.order_cost[s] + q * price(D, s, i, q)
                      for q, s in pairs if q > 0)
            for stock, c in best.items():
                new = stock + int(D.transit.get((i, t), 0)) + sum(qs) \
                    - int(D.demand[i, t])
                if D.safety[i] <= new <= top:
                    val = c + pay + D.hold[i] * new
                    if val < nxt.get(new, float("inf")):
                        nxt[new] = val
        best = nxt
    return min(best.values()) if best else float("inf")


def exposure(D: ProcureData, orders: dict[tuple[str, str, int], float],
             supplier: str) -> tuple[float, int | None]:
    """Largest stock-out [unit, summed over items] if any one order
    week of `supplier` is never delivered, and that week. Simulated
    by check(), with no reaction to the loss."""
    worst, when = 0.0, None
    for w in sorted({t for (_i, s, t) in orders if s == supplier}):
        rest = {k: q for k, q in orders.items()
                if not (k[1] == supplier and k[2] == w)}
        st = check(D, rest).stock
        short = sum(max(0.0, -min(st[i, t] for t in D.weeks))
                    for i in D.items)
        if short > worst + TOL:
            worst, when = short, w
    return worst, when
