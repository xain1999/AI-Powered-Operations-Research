"""Chapter 15: parametric analysis by re-solving. The optimal
contribution as machining capacity changes, (a) in week 1 alone and
(b) by the same number of hours in every week, against the straight
line the shadow prices predict. Writes param_all.dat."""
import math
from dataclasses import replace

import numpy as np

from aior import diagnose as dg
from aior import sensitivity as sn
from aior.data.kestrelwood import plant_data
from aior.models import plant_pyomo as pp

D = plant_data()
WEEKS = D.weeks


def value(extra: dict[int, float]) -> float:
    u = dict(D.u)
    for t, h in extra.items():
        u["m", t] += h
    rep = dg.solve(pp.build(replace(D, u=u)))
    assert rep.optimal
    return float(rep.objective)   # type: ignore[arg-type]


base = value({})
duals = sn.ranging(pp.build(D))
slope = sum(duals[f"cap[m,{t}]"].dual for t in WEEKS)

# (a) week 1 alone: walk the ranges from 100 h upwards. Each range
# gives the dual and where it stops holding; just past that point
# the solver finds the next basis. Equal duals are merged.
def ranged(h: float) -> sn.RowRange:
    u = {**D.u, ("m", 1): h}
    return sn.ranging(pp.build(replace(D, u=u)))["cap[m,1]"]


segs: list[list[float]] = []               # [from, to, dual]
a = h = 100.0
while True:
    r = ranged(h)
    hi = math.inf if r.dual < 1e-9 else r.hi
    if segs and abs(segs[-1][2] - r.dual) < 1e-6:
        segs[-1][1] = hi
    else:
        segs.append([a, hi, r.dual])
    if hi == math.inf:
        break
    a, h = hi, hi + 1e-4
print("week-1 machining capacity [h]: rate of the optimal value")
for a, b, dual in segs:
    print(f"  {a:6.2f} to {b:6.2f} h: {dual:6.2f} USD/h")

# check: integrate the rates and compare with re-solving
f100 = value({1: 100.0 - D.u["m", 1]})
worst = 0.0
for g in np.arange(100.0, 300.0, 0.5):
    pred = f100 + sum(d * (min(g, b) - a) for a, b, d in segs if g > a)
    worst = max(worst, abs(pred - value({1: g - D.u["m", 1]})))
print(f"  largest difference from re-solving, 100 to 300 h: "
      f"{worst:.1e} USD")

# (b) the same extra hours in every week, against the tangent line
print(f"sum of the four machining shadow prices: {slope:.2f} USD/h")
with open("ch15/param_all.dat", "w") as fh:
    fh.write("extra gain predicted\n")
    for e in range(0, 101, 2):
        gain = value({t: float(e) for t in WEEKS}) - base
        fh.write(f"{e} {gain:.2f} {slope * e:.2f}\n")
        if e in (10, 20, 40, 60, 80, 100):
            print(f"  +{e:3d} h/week: re-solved gain {gain:8.2f}, "
                  f"shadow-price estimate {slope * e:8.2f} USD")
