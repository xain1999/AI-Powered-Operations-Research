"""Listing 7.3 -- Faulty Draft 7.1 tested: a local solver started at
different points, a global solver, and enumeration of vertices."""
from aior.data.kestrelwood import supplier_data
from aior.models import sourcing

S = supplier_data()
starts = [{"S1": 600, "S2": 600, "S3": 550},
          {"S1": 100, "S2": 900, "S3": 750},
          {"S1": 0, "S2": 0, "S3": 1750}]
for st in starts:
    r = sourcing.solve(S, "ipopt", st)
    q = {s: round(v) for s, v in r["q"].items()}
    print(f"Ipopt from {list(st.values())}: {r['status']}, "
          f"cost {r['cost']:,.1f}, q={list(q.values())}")
g = sourcing.solve(S, "couenne")
print(f"Couenne (global): {g['status']}, cost {g['cost']:,.1f}, "
      f"q={[round(v) for v in g['q'].values()]}")
best = min(sourcing.vertices(S), key=lambda q: sourcing.cost(S, q))
print(f"best of {len(sourcing.vertices(S))} vertices: "
      f"{sourcing.cost(S, best):,.1f}")
