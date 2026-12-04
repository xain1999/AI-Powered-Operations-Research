"""Chapter 20: shift scheduling as set covering. The LP relaxation
of the day-only model is integral (interval matrix); the cyclic
model need not be, as the small example shows."""
from aior.data.kestrelwood import hourly_requirements
from aior.models import workforce as wf

req = hourly_requirements()
print("operators needed by hour:", " ".join(map(str, req)))
for cyclic in (False, True):
    lp = wf.cover(req, cyclic=cyclic, integer=False)
    ip = wf.cover(req, cyclic=cyclic, integer=True)
    frac = sum(abs(v - round(v)) > 1e-9 for v in lp["x"].values())
    used = {s: round(v) for s, v in ip["x"].items() if v > 0.5}
    kind = "around the clock" if cyclic else "within the day  "
    print(f"8-hour shifts {kind}: LP {lp['shifts']:.2f} "
          f"({frac} fractional), integer {ip['shifts']:.0f}; "
          f"starts {used}")
lp = wf.cover([1, 1, 1], length=2, cyclic=True, integer=False)
ip = wf.cover([1, 1, 1], length=2, cyclic=True, integer=True)
print(f"cyclic example, 3 periods, 2-period shifts: LP "
      f"{lp['shifts']:.2f} with x = "
      f"{[round(v, 2) for v in lp['x'].values()]}, integer "
      f"{ip['shifts']:.0f}")
