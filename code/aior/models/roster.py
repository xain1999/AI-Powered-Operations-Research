"""Roster for Chapter 20: two weeks, named operators, CP-SAT.
Hard rules: coverage, one shift a day, 11 hours' rest, at most five
shifts in any seven consecutive days, at most three nights in a row,
a qualified lead in every crew, and a range of shifts per person.
Soft goals: requested days off, night preferences, fair weekends."""
from __future__ import annotations

from ortools.sat.python import cp_model

from ..data.kestrelwood import Staff

# (shift today, shift tomorrow) with less than 11 h rest between
# them, for D 06-14, E 14-22, N 22-06
FORBIDDEN = [("E", "D"), ("N", "D"), ("N", "E")]
WEEKEND = (6, 7, 13, 14)


RULES = ("lead", "rest", "window", "nights", "range")


def build(staff: Staff, need: dict[tuple[int, str], int],
          days: list[int], shifts: list[str], lo: int, hi: int,
          window: str = "sliding", rules: tuple = RULES):
    E = staff.names
    md = cp_model.CpModel()
    w = {(e, d, s): md.new_bool_var(f"w_{e}_{d}_{s}")
         for e in E for d in days for s in shifts}
    for d in days:
        for s in shifts:
            md.add(sum(w[e, d, s] for e in E) == need.get((d, s), 0))
            if need.get((d, s), 0) and "lead" in rules:
                md.add(sum(w[e, d, s] for e in staff.lead) >= 1)
    for e in E:
        for d in days:
            md.add_at_most_one(w[e, d, s] for s in shifts)
            if d + 1 in days and "rest" in rules:
                for a, b in FORBIDDEN:
                    md.add_bool_or([~w[e, d, a], ~w[e, d + 1, b]])
        work = {d: sum(w[e, d, s] for s in shifts) for d in days}
        if window == "sliding":          # any 7 consecutive days
            starts = [d for d in days if d + 6 in days]
        else:                            # calendar weeks only
            starts = [d for d in days if (d - 1) % 7 == 0]
        if "window" not in rules:
            starts = []
        for d0 in starts:
            md.add(sum(work[d] for d in range(d0, d0 + 7)) <= 5)
        for d0 in days:
            if d0 + 3 in days and "nights" in rules:
                md.add(sum(w[e, d, "N"]
                           for d in range(d0, d0 + 4)) <= 3)
        total = sum(work.values())
        if "range" in rules:
            md.add(total >= lo)
            md.add(total <= hi)
    # soft goals
    off = [w[e, d, s] for e in E for d in staff.off[e] for s in shifts]
    night = [w[e, d, "N"] for e in staff.no_nights for d in days]
    wk = {e: sum(w[e, d, s] for d in WEEKEND if d in days
                 for s in shifts) for e in E}
    most = md.new_int_var(0, 8, "most")
    least = md.new_int_var(0, 8, "least")
    for e in E:
        md.add(wk[e] <= most)
        md.add(wk[e] >= least)
    md.minimize(10 * sum(off) + 3 * sum(night) + 5 * (most - least))
    return md, w


def solve(staff: Staff, need: dict[tuple[int, str], int],
          days: list[int], shifts: list[str], lo: int, hi: int,
          window: str = "sliding", seconds: float = 60.0,
          rules: tuple = RULES) -> dict:
    md, w = build(staff, need, days, shifts, lo, hi, window, rules)
    sv = cp_model.CpSolver()
    sv.parameters.max_time_in_seconds = seconds
    sv.parameters.num_workers = 1                 # reproducible
    sv.parameters.random_seed = 2026
    st = sv.solve(md)
    name = sv.status_name(st)
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return {"status": name, "plan": {}}
    plan = {(e, d): s for (e, d, s), v in w.items() if sv.value(v)}
    return {"status": name, "plan": plan,
            "objective": sv.objective_value,
            "bound": sv.best_objective_bound}


def conflicting_rules(staff: Staff, need: dict[tuple[int, str], int],
                      days: list[int], shifts: list[str], lo: int,
                      hi: int, seconds: float = 30.0) -> list[str]:
    """A minimal set of rule groups that cannot all hold, found by a
    deletion filter (Chinneck's method, at the level of rules).
    Coverage and one shift a day are always kept."""
    keep = list(RULES)
    for r in RULES:
        trial = tuple(x for x in keep if x != r)
        out = solve(staff, need, days, shifts, lo, hi,
                    seconds=seconds, rules=trial)
        if out["status"] == "INFEASIBLE":
            keep = list(trial)
    return keep
