"""Independent checks of a roster (Chapter 20), written from the
rules as stated to the planners, not from the model."""
from __future__ import annotations

from ..data.kestrelwood import Staff
from ..models.roster import FORBIDDEN, WEEKEND


def check(staff: Staff, plan: dict[tuple[str, int], str],
          need: dict[tuple[int, str], int], days: list[int],
          lo: int, hi: int) -> list[str]:
    bad = []
    for (d, s), k in need.items():
        crew = [e for e in staff.names if plan.get((e, d)) == s]
        if len(crew) != k:
            bad.append(f"day {d} {s}: {len(crew)} on shift, need {k}")
        if k and not set(crew) & staff.lead:
            bad.append(f"day {d} {s}: no lead")
    for e in staff.names:
        on = [d for d in days if (e, d) in plan]
        if not lo <= len(on) <= hi:
            bad.append(f"{e}: {len(on)} shifts, allowed {lo}-{hi}")
        for d in days:
            a, b = plan.get((e, d)), plan.get((e, d + 1))
            if (a, b) in FORBIDDEN:
                bad.append(f"{e}: {a} on day {d} then {b}, rest < 11 h")
            span = range(d, d + 7)
            if all(x in days for x in span):
                n = sum((e, x) in plan for x in span)
                if n > 5:
                    bad.append(f"{e}: {n} shifts on days {d}-{d + 6}")
            run = range(d, d + 4)
            if all(plan.get((e, x)) == "N" for x in run):
                bad.append(f"{e}: 4 nights from day {d}")
    return bad


def soft(staff: Staff, plan: dict[tuple[str, int], str]) -> dict:
    off = sum((e, d) in plan for e in staff.names for d in staff.off[e])
    nights = sum(plan.get((e, d)) == "N" for e in staff.no_nights
                 for d in range(1, 15))
    wk = [sum((e, d) in plan for d in WEEKEND) for e in staff.names]
    return {"days_off_refused": off, "unwanted_nights": nights,
            "weekend_spread": max(wk) - min(wk)}
