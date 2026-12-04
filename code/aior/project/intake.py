"""Chapter 21: read the procurement files as received, validate them,
and clean them by explicit rules that leave a change log."""
from __future__ import annotations

import csv
import json
import statistics as st
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path

from ..data.kestrelwood import procurement_raw


@dataclass(frozen=True)
class ProcureData:
    items: list[str]
    suppliers: list[str]
    weeks: list[int]
    demand: dict[tuple[str, int], float]   # (i, t)          unit
    tiers: dict[tuple[str, str], list[tuple[float, float]]]
    #        (s, i) -> [(min qty, price)], ascending   unit, USD/unit
    lead: dict[str, int]                   # weeks from order to use
    cap: dict[str, float]                  # unit/week, all items
    order_cost: dict[str, float]           # USD per order week
    hold: dict[str, float]                 # USD/(unit*week)
    volume: dict[str, float]               # m3/unit
    safety: dict[str, float]               # unit
    start: dict[str, float]                # stock before week 1, unit
    transit: dict[tuple[str, int], float]  # (i, t) arriving, unit
    storage: float                         # m3


@dataclass(frozen=True)
class Issue:
    check: str
    where: str
    detail: str


def write_raw(folder: Path, seed: int = 2026) -> None:
    """The files as Kestrelwood's planners sent them."""
    R = procurement_raw(seed)
    folder.mkdir(parents=True, exist_ok=True)
    for name in ("demand", "quotes"):
        rows = R[name]
        with open(folder / f"{name}.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    site = {k: R[k] for k in ("weeks", "suppliers", "items", "transit",
                              "storage_m3")}
    (folder / "site.json").write_text(json.dumps(site, indent=1))


def read_raw(folder: Path) -> dict:
    def rows(name: str) -> list[dict]:
        with open(folder / f"{name}.csv", newline="") as fh:
            return list(csv.DictReader(fh))
    R = json.loads((folder / "site.json").read_text())
    R["demand"] = [{"week": int(r["week"]), "item": r["item"],
                    "units": float(r["units"])} for r in rows("demand")]
    R["quotes"] = [{"supplier": r["supplier"], "item": r["item"],
                    "min_qty": float(r["min_qty"]),
                    "price": float(r["price"]), "unit": r["unit"]}
                   for r in rows("quotes")]
    return R


def validate(R: dict) -> list[Issue]:
    """Checks written from the data dictionary, before any model."""
    out: list[Issue] = []
    items = [x["item"] for x in R["items"]]
    weeks = range(1, R["weeks"] + 1)
    d = {(r["item"], r["week"]): r["units"] for r in R["demand"]}
    for i in items:
        for t in weeks:
            if (i, t) not in d:
                out.append(Issue("complete", f"demand {i} week {t}",
                                 "missing"))
        vals = [d[i, t] for t in weeks if (i, t) in d]
        med = st.median(vals)
        for t in weeks:
            if (i, t) in d and not 0 <= d[i, t] <= 3 * med:
                out.append(Issue("range", f"demand {i} week {t}",
                                 f"{d[i, t]:,.0f} against median "
                                 f"{med:,.0f}"))
    for q in R["quotes"]:
        if q["unit"] != "USD/unit":
            where = (f"quote {q['supplier']} {q['item']} from "
                     f"{q['min_qty']:,.0f}")
            out.append(Issue("unit", where, f"unit is {q['unit']}"))
    for i in items:
        ps = [q["price"] for q in R["quotes"] if q["item"] == i]
        med = st.median(ps)
        for q in R["quotes"]:
            ok = 0.5 * med <= q["price"] <= 2 * med
            if q["item"] == i and not ok:
                out.append(Issue("range", f"quote {q['supplier']} {i} "
                                 f"from {q['min_qty']:,.0f}",
                                 f"{q['price']:,.2f} against median "
                                 f"{med:,.2f}"))
    for s in {q["supplier"] for q in R["quotes"]}:
        for i in items:
            tier = sorted((q["min_qty"], q["price"])
                          for q in R["quotes"]
                          if q["supplier"] == s and q["item"] == i)
            if not tier or tier[0][0] != 0:
                out.append(Issue("tiers", f"quote {s} {i}",
                                 "no price from zero units"))
            if any(b[1] > a[1] for a, b in pairwise(tier)):
                out.append(Issue("tiers", f"quote {s} {i}",
                                 "price rises with quantity"))
    return out


def screen(D: ProcureData) -> list[Issue]:
    """Necessary conditions for a feasible plan, checked on the clean
    data before the first solve."""
    out = []
    first = 1 + min(D.lead.values())        # earliest new arrival
    for i in D.items:
        stock = D.start[i]
        for t in range(1, first):
            stock += D.transit.get((i, t), 0.0) - D.demand[i, t]
        if stock < D.safety[i]:
            out.append(Issue("screen", f"item {i}",
                             f"stock {stock:,.0f} before week {first}"
                             f" is below safety stock "
                             f"{D.safety[i]:,.0f}"))
    need = sum(D.demand.values())
    can = sum(D.cap[s] * max(0, len(D.weeks) - D.lead[s])
              for s in D.suppliers)
    if can < need:
        out.append(Issue("screen", "capacity",
                         f"{can:,.0f} < {need:,.0f}"))
    v0 = sum(D.volume[i] * D.start[i] for i in D.items)
    if v0 > D.storage:
        out.append(Issue("screen", "storage", f"start {v0:.1f} m3"))
    return out


def clean(R: dict) -> tuple[ProcureData, list[str]]:
    """Apply the cleaning rules and log every change."""
    log: list[str] = []
    items = [x["item"] for x in R["items"]]
    weeks = list(range(1, R["weeks"] + 1))
    d = {(r["item"], r["week"]): r["units"] for r in R["demand"]}
    for i in items:                      # rule D1: decimal slips
        med = st.median([d[i, t] for t in weeks if (i, t) in d])
        for t in weeks:
            if (i, t) in d and 7 <= d[i, t] / med <= 13:
                log.append(f"D1 demand {i} week {t}: {d[i, t]:,.0f} "
                           f"-> {d[i, t] / 10:,.0f}, decimal slip "
                           "(to confirm)")
                d[i, t] /= 10
    for i in items:                      # rule D2: gaps
        for t in weeks:
            if (i, t) not in d:
                near = [d[i, u] for u in (t - 1, t + 1) if (i, u) in d]
                d[i, t] = round(sum(near) / len(near))
                log.append(f"D2 demand {i} week {t}: missing -> "
                           f"{d[i, t]:,.0f}, mean of neighbors "
                           "(to confirm)")
    tiers: dict[tuple[str, str], list[tuple[float, float]]] = {}
    for q in R["quotes"]:                # rule Q1: per-hundred prices
        p = q["price"]
        if q["unit"] == "USD/100":
            p = round(p / 100, 4)
            log.append(f"Q1 quote {q['supplier']} {q['item']} from "
                       f"{q['min_qty']:,.0f}: {q['price']:,.2f} "
                       f"USD/100 -> {p:,.2f} USD/unit")
        elif q["unit"] != "USD/unit":
            raise ValueError(f"no rule for unit {q['unit']}")
        tiers.setdefault((q["supplier"], q["item"]), []).append(
            (q["min_qty"], p))
    sup = R["suppliers"]
    D = ProcureData(
        items=items, suppliers=[x["supplier"] for x in sup],
        weeks=weeks,
        demand=d, tiers={k: sorted(v) for k, v in tiers.items()},
        lead={x["supplier"]: x["lead"] for x in sup},
        cap={x["supplier"]: float(x["capacity"]) for x in sup},
        order_cost={x["supplier"]: float(x["order_cost"]) for x in sup},
        hold={x["item"]: x["hold"] for x in R["items"]},
        volume={x["item"]: x["volume"] for x in R["items"]},
        safety={x["item"]: float(x["safety"]) for x in R["items"]},
        start={x["item"]: float(x["start"]) for x in R["items"]},
        transit={(x["item"], x["week"]): float(x["units"])
                 for x in R["transit"]},
        storage=float(R["storage_m3"]))
    return D, log


def to_raw(D: ProcureData) -> dict:
    """The clean data in the raw layout, so that validate() can be run
    on it again."""
    return {"weeks": len(D.weeks), "storage_m3": D.storage,
            "demand": [{"week": t, "item": i, "units": v}
                       for (i, t), v in D.demand.items()],
            "quotes": [{"supplier": s, "item": i, "min_qty": b,
                        "price": p, "unit": "USD/unit"}
                       for (s, i), tier in D.tiers.items()
                       for b, p in tier],
            "items": [{"item": i} for i in D.items]}
