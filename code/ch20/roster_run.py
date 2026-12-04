"""Chapter 20: rosters for the plans of plan.py, the drafted
calendar-week rule, and the rule conflict for nine operators. Writes
roster.out (stdout), tab_log.tex and tab_grid.tex."""
import json
import math

from aior.data.kestrelwood import finishing, operators
from aior.models import roster
from aior.verify import roster_checks as rc

F = finishing()
log = []


def need_of(key: str) -> dict:
    with open(f"ch20/need_{key}.json") as fh:
        return {(t, s): k for t, s, k in json.load(fh)}


def run(step: str, who: str, key: str, n: int,
        window: str = "sliding") -> dict:
    need, S = need_of(key), operators(n=n)
    tot = sum(need.values())
    lo, hi = math.floor(tot / n), math.ceil(tot / n)
    out = roster.solve(S, need, F.days, F.shifts, lo, hi,
                       window=window, seconds=60)
    if not out["plan"]:
        why = roster.conflicting_rules(S, need, F.days, F.shifts,
                                       lo, hi)
        note = "conflicting rules: " + ", ".join(why)
        print(f"{step}: {out['status']}; {note}")
        log.append((step, who, out["status"], "--", note))
        return out
    bad = rc.check(S, out["plan"], need, F.days, lo, hi)
    soft = rc.soft(S, out["plan"])
    note = (f"{len(bad)} violations, e.g. {bad[0]}" if bad else
            f"{soft['days_off_refused']} of {2 * n} days off refused")
    print(f"{step}: {out['status']}, {tot} shifts for {n} operators "
          f"({lo}-{hi} each); checker {len(bad)} violations; {soft}")
    for b in bad[:3]:
        print(f"    {b}")
    log.append((step, who, out["status"], str(len(bad)), note))
    out["staff"] = S
    return out


run("plan for 9, roster", "analyst", "9a", 9)
run("plan for 9 with run limit, roster", "analyst", "9b", 9)
run("plan for 11, drafted roster", "AI draft", "11", 11, "calendar")
good = run("plan for 11, roster", "analyst", "11", 11)

with open("ch20/tab_log.tex", "w") as fh:
    for step, who, status, nbad, note in log:
        fh.write(f"{step} & {who} & {status.lower()} & {nbad} & "
                 f"{note}\\\\\n")
S = good["staff"]
with open("ch20/tab_grid.tex", "w") as fh:
    for e in S.names:
        mark = e + ("*" if e in S.lead else "")
        cells = []
        for d in F.days:
            s = good["plan"].get((e, d), "")
            cells.append(f"\\underline{{{s or 'x'}}}" if d in S.off[e]
                         else s or "\\textperiodcentered")
        fh.write(f"\\texttt{{{mark}}} & " + " & ".join(cells)
                 + "\\\\\n")
