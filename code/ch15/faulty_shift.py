"""Faulty Draft 15.1: an AI interpretation that values a 40-hour shift
by multiplying shadow prices by hours. Checked by ranging and by
re-solving."""
from dataclasses import replace

from aior import diagnose as dg
from aior import sensitivity as sn
from aior.data.kestrelwood import plant_data
from aior.models import plant_pyomo as pp

SHIFT, COST = 40.0, 1200.0                  # [h/week], [USD/week]
D = plant_data()
rng = sn.ranging(pp.build(D))
duals = [rng[f"cap[m,{t}]"].dual for t in D.weeks]

# [AI exhibit - constructed] "value = shadow price x extra hours"
claim = sum(duals) * SHIFT
print(f"claimed gain {claim:,.2f} USD against cost "
      f"{COST * len(D.weeks):,.2f}: net {claim - COST * 4:+,.2f}")

for t in D.weeks:
    r = rng[f"cap[m,{t}]"]
    print(f"  week {t}: dual {r.dual:.2f} holds up to "
          f"{r.hi - D.u['m', t]:+.2f} h")
u = {k: v + SHIFT if k[0] == "m" else v for k, v in D.u.items()}
gain = (dg.solve(pp.build(replace(D, u=u))).objective
        - dg.solve(pp.build(D)).objective)
print(f"re-solved gain {gain:,.2f} USD: net {gain - COST * 4:+,.2f}")
