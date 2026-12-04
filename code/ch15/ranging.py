"""Chapter 15: shadow prices and their ranges for the Kestrelwood
plan (Model 4.1), checked by re-solving. Writes tab_ranging.tex."""
from dataclasses import replace

from aior import sensitivity as sn
from aior.data.kestrelwood import plant_data
from aior.models import plant_pyomo as pp

D = plant_data()
rng = sn.ranging(pp.build(D))

SHOW = ["cap[m,1]", "cap[m,2]", "cap[m,3]", "cap[m,4]", "cap[f,1]",
        "contract[H,1]", "ceil[F,1]", "endstock[H]"]
with open("ch15/tab_ranging.tex", "w") as fh:
    for name in SHOW:
        r = rng[name]
        dual = 0.0 if abs(r.dual) < 5e-3 else r.dual
        fh.write(f"\\texttt{{{name}}} & {r.activity:.1f} & "
                 f"{dual:.2f} & {r.lo:.2f} & {r.hi:.2f}\\\\\n")


def machining(t: int, value: float):
    """The model with week-t machining capacity set to value."""
    def build(delta: float):
        u = {**D.u, ("m", t): value + delta}
        return pp.build(replace(D, u=u))
    return build


# check the reported range of cap[m,1] by re-solving on both sides
r = rng["cap[m,1]"]
print(f"cap[m,1]: dual {r.dual:.4f}, range [{r.lo:.2f}, {r.hi:.2f}]")
for at in (r.lo, D.u["m", 1], r.hi):
    left, right = sn.rates(machining(1, at), step=0.5)
    print(f"  capacity {at:7.2f} h: rate left {left:7.4f}, "
          f"right {right:7.4f} USD/h")

# at the end of the range the vertex is degenerate
at = machining(1, r.hi)(0.0)
deg = sn.ranging(at)["cap[m,1]"]
left, right = sn.rates(machining(1, r.hi), step=0.01)
print(f"at {r.hi:.2f} h the solver reports dual {deg.dual:.4f}; "
      f"rates left {left:.4f}, right {right:.4f}")

# finishing is fully used in weeks 1 and 2 with a zero dual
for t in (1, 2):
    def fin(delta: float, t: int = t):
        u = {**D.u, ("f", t): D.u["f", t] + delta}
        return pp.build(replace(D, u=u))
    left, right = sn.rates(fin, step=1.0)
    left, right = round(left, 4) + 0.0, round(right, 4) + 0.0
    print(f"finishing week {t} (60 h, dual 0): rates left "
          f"{left:.4f}, right {right:.4f} USD/h")
