"""Chapter 15 case: should Kestrelwood add a second machining shift?
A shift adds SHIFT hours of machining in a week at a fixed cost per
week. The MILP chooses the weeks; enumeration of all 16 week sets
checks it. Writes shift.out (stdout) and tab_shift.tex."""
import itertools
from dataclasses import replace

import pyomo.environ as pyo

from aior import diagnose as dg
from aior.data.kestrelwood import PlantData, plant_data
from aior.models import plant_pyomo as pp

SHIFT = 40.0       # machining hours added per week [h]
COST = 1200.0      # cost of running the shift for a week [USD]
                   # (illustrative: wages, supervision, energy)
D = plant_data()


def with_shift(D: PlantData, cost: float, relax: bool = False):
    """Model 4.1 plus z_t = 1 if the shift runs in week t."""
    m = pp.build(D)
    m.z = pyo.Var(m.T, within=pyo.UnitInterval if relax
                  else pyo.Binary)
    for t in m.T:
        con = m.cap["m", t]
        con.set_value(con.body - SHIFT * m.z[t] <= con.upper)
    m.obj.expr = m.obj.expr - sum(cost * m.z[t] for t in m.T)
    return m


def fixed(D: PlantData, weeks, cost: float) -> float:
    """Net contribution with the shift in the given weeks."""
    u = dict(D.u)
    for t in weeks:
        u["m", t] += SHIFT
    rep = dg.solve(pp.build(replace(D, u=u)))
    return float(rep.objective) - cost * len(weeks)  # type: ignore


def best(D: PlantData, cost: float):
    m = with_shift(D, cost)
    rep = dg.solve(m)
    assert rep.optimal
    weeks = tuple(t for t in D.weeks if pyo.value(m.z[t]) > 0.5)
    return weeks, float(rep.objective), m  # type: ignore[arg-type]


base = fixed(D, (), COST)
weeks, val, m = best(D, COST)
print(f"no shift: {base:,.2f} USD")
print(f"MILP: shift in weeks {list(weeks)}, {val:,.2f} USD "
      f"(gain {val - base:+,.2f})")
print(f"shift in all four weeks: {fixed(D, D.weeks, COST):,.2f} USD "
      f"(gain {fixed(D, D.weeks, COST) - base:+,.2f})")

# independent check: enumerate every set of weeks
sets = [s for k in range(5) for s in itertools.combinations(D.weeks, k)]
enum = {s: fixed(D, s, COST) for s in sets}
top = max(enum, key=enum.__getitem__)
print(f"enumeration of {len(sets)} week sets: best {list(top)}, "
      f"{enum[top]:,.2f} USD")
for s in [(1,), (2,), (3,), (4,), (2, 3)]:
    print(f"  weeks {list(s)!s:8s} gross gain "
          f"{enum[s] + COST * len(s) - base:8.2f} USD")

# the LP relaxation and the duals of the MILP mislead
r = with_shift(D, COST, relax=True)
dg.solve(r)
print("LP relaxation z:",
      [round(pyo.value(r.z[t]), 3) for t in D.weeks])
fix = pp.build(replace(D, u={**D.u, **{("m", t): D.u["m", t] + SHIFT
                                       for t in weeks}}))
pyo.SolverFactory("appsi_highs").solve(fix)     # loads the duals
for t in D.weeks:
    if t not in weeks:
        pi = fix.dual[fix.cap["m", t]]
        add = enum[tuple(sorted((*weeks, t)))] - enum[weeks]
        print(f"  week {t}: dual {pi:.2f} USD/h x {SHIFT:.0f} h = "
              f"{pi * SHIFT:,.0f}; adding the shift changes the net "
              f"value by {add:+,.2f}")

# what-if: demand level and shift cost
print("what-if (demand factor, cost per week): best weeks, net gain")
POLICIES = [(), (3,), (2, 3), (1, 2, 3, 4)]
regret = {pol: 0.0 for pol in POLICIES}
with open("ch15/tab_shift.tex", "w") as fh:
    for f in (0.9, 1.0, 1.1, 1.2):
        Df = replace(D, d={k: v * f for k, v in D.d.items()})
        cells = []
        for cost in (900.0, 1200.0, 1500.0):
            w, v, _ = best(Df, cost)
            g = v - fixed(Df, (), cost)
            print(f"  {f:.1f} {cost:6.0f}: {list(w)!s:12s} {g:+9.2f}")
            for pol in POLICIES:
                regret[pol] = max(regret[pol], v - fixed(Df, pol, cost))
            label = ",".join(map(str, w)) if w else "none"
            cells.append(f"{label} & {g:,.0f}")
        fh.write(f"{f:.1f} & " + " & ".join(cells) + "\\\\\n")
print("largest regret over the 12 cases [USD]:")
for pol, reg in regret.items():
    print(f"  shift in weeks {list(pol)!s:13s} {reg:8.2f}")
