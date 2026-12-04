"""Chapter 18: the data summary table (tab_data.tex)."""
from aior.data.kestrelwood import supply_network

S = supply_network()
rows = []
for k in S.plants:
    cost = f"{S.prod_cost['S', k]:.0f} / {S.prod_cost['L', k]:.0f}"
    rows.append((f"Plant {k}", S.xy[k], f"{S.prod_cap[k]:.0f}", "--",
                 cost))
for j in S.dcs:
    rows.append((f"DC {j}", S.xy[j], f"{S.throughput[j]:.0f}",
                 f"{S.storage[j]:.0f}", "--"))
with open("ch18/tab_data.tex", "w") as fh:
    for name, (x, y), cap, store, cost in rows:
        fh.write(f"{name} & {x:.0f}, {y:.0f} & {cap} & {store} & "
                 f"{cost}\\\\\n")
week = {t: sum(v for (_, _, u), v in S.demand.items() if u == t)
        for t in S.weeks}
print("demand by week [pallet]:", list(week.values()))
print(f"total {sum(week.values())}, small parts "
      f"{sum(v for (f, _, _), v in S.demand.items() if f == 'S')}")
lanes = sorted(S.truck_cost.values())
print(f"truck cost per lane: {lanes[0]:,.0f} to {lanes[-1]:,.0f} USD")
