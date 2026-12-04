"""Sections 12.2-12.5 -- capacity plans compared on 10,000 fresh
demand scenarios: mean-value plan, stochastic (SAA) plan, robust
plans, and perfect information. Writes tab_policies.tex."""
from pathlib import Path

import numpy as np

from aior.data.kestrelwood import capacity_data, demand_scenarios
from aior.models import capacity as cp

C = capacity_data()
train = demand_scenarios(C, 200, seed=1)        # for optimization
test = demand_scenarios(C, 10_000, seed=999)    # for evaluation only
delta = {p: 0.4 * C.mu[p] for p in C.products}

plans = {"mean value (EV)": cp.mean_value(C),
         "stochastic, SAA N=200": cp.saa(C, train)[0]}
for g in (1, 2, 4):
    plans[f"robust, Gamma={g}"] = cp.robust(C, g, delta)

rows, prof = [], {}
for name, K in plans.items():
    profit, fill = cp.evaluate(C, K, test, fill=True)
    half = 1.96 * profit.std(ddof=1) / np.sqrt(len(profit))
    prof[name] = profit
    print(f"{name:22} K=({K['m']:6.0f},{K['a']:6.0f},{K['f']:5.0f})"
          f"  E[profit] {profit.mean():9,.0f} +/- {half:4,.0f}"
          f"  5% {np.quantile(profit, 0.05):8,.0f}"
          f"  P(all served) {np.mean(fill > 1 - 1e-9):5.1%}")
    label = name.replace("Gamma", "$\\Gamma$")
    rows.append(f"{label} & {K['m']:,.0f} & {K['a']:,.0f} & "
                f"{K['f']:,.0f} & {profit.mean():,.0f} & "
                f"{np.quantile(profit, 0.05):,.0f} & "
                f"{100 * np.mean(fill > 1 - 1e-9):.1f}\\\\\n")
# Estimates, not exact values: RP is the value of one SAA candidate
# plan, and all three are sample means over the same test scenarios.
wsv = cp.wait_and_see(C, test)
sp, ev = prof["stochastic, SAA N=200"], prof["mean value (EV)"]
print(f"perfect information (WS) E[profit] {wsv.mean():,.0f}")


def paired(d: np.ndarray) -> str:
    h = 1.96 * d.std(ddof=1) / np.sqrt(len(d))
    return f"{d.mean():,.0f} +/- {h:,.0f}"


print(f"EVPI estimate = WS - SAA plan = {paired(wsv - sp)}")
print(f"VSS estimate = SAA plan - EV plan = {paired(sp - ev)}"
      " (paired, same scenarios)")
(Path(__file__).parent / "tab_policies.tex").write_text("".join(rows))
