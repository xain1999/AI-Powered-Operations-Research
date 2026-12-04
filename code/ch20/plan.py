"""Chapter 20: the finishing plan, production first versus
integrated with staffing, and with a headcount of nine. Writes
plan.out (stdout), tab_plan.tex and the shift needs as JSON."""
import json

from aior.data.kestrelwood import finishing
from aior.models import workforce as wf

F = finishing()
hours = sum(F.demand[p, t] * F.hours[p] for p in F.products
            for t in F.days)
print(f"demand over 14 days needs {hours:.1f} finishing hours; a "
      f"shift gives {F.shift_h} h with a crew of {F.crew}")
RUNS = [("production first, then shifts", dict(integrated=False)),
        ("integrated", dict(integrated=True)),
        ("integrated, 9 operators", dict(headcount=9)),
        ("integrated, 9 operators, at most 3 full days in a row",
         dict(headcount=9, full_run=3))]
rows = []
for name, kw in RUNS:
    r = wf.solve(F, **kw)  # type: ignore[arg-type]
    opened = sum(r["open"].values())
    full = sum(all(r["open"][s, t] for s in F.shifts) for t in F.days)
    print(f"{name}: {r['status']}, {r['total']:,.2f} USD "
          f"(shifts {r['parts']['shifts']:,.0f}, setups "
          f"{r['parts']['setups']:,.0f}, holding "
          f"{r['parts']['holding']:,.0f}); {opened} shifts, "
          f"{full} days with all three")
    rows.append((name, r))
    key = {"integrated": "11", "integrated, 9 operators": "9a",
           "integrated, 9 operators, at most 3 full days in a row":
           "9b"}.get(name)
    if key:
        need = [[t, s, F.crew * v] for (s, t), v in r["open"].items()]
        with open(f"ch20/need_{key}.json", "w") as fh:
            json.dump(need, fh)
base = rows[1][1]["total"]
with open("ch20/tab_plan.tex", "w") as fh:
    for name, r in rows:
        p = r["parts"]
        fh.write(f"{name} & {p['shifts']:,.0f} & {p['setups']:,.0f} & "
                 f"{p['holding']:,.0f} & {r['total']:,.0f} & "
                 f"{r['total'] - base:+,.0f}\\\\\n")
