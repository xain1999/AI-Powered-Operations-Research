"""Section 12.3 -- the optimizer's curse in SAA. For each sample size
N, 20 independent samples are optimized; the in-sample optimal values
are compared with the true value of the same plans, estimated on
10,000 fresh scenarios."""
import numpy as np

from aior.data.kestrelwood import capacity_data, demand_scenarios
from aior.models import capacity as cp

C = capacity_data()
test = demand_scenarios(C, 10_000, seed=999)
print(f"{'N':>4} {'in-sample':>10} {'out-of-sample':>14} {'bias':>7}"
      f" {'spread of K_m':>14}")
for N in (10, 50, 200):
    ins, oos, km = [], [], []
    for rep in range(20):
        K, v = cp.saa(C, demand_scenarios(C, N, seed=1000 * N + rep))
        ins.append(v)
        oos.append(cp.evaluate(C, K, test).mean())
        km.append(K["m"])
    print(f"{N:4d} {np.mean(ins):10,.0f} {np.mean(oos):14,.0f}"
          f" {np.mean(ins) - np.mean(oos):7,.0f}"
          f" {min(km):7,.0f}-{max(km):,.0f}")
