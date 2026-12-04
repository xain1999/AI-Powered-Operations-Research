"""Listing 10.3 -- how much can the road network carry per year from
the western half of the region (x < 150 km) into the eastern district
(x > 200 km)? Max flow by NetworkX and by LP, and the min-cut
certificate checked from the data."""
import textwrap

import networkx as nx
import numpy as np
from scipy.optimize import linprog

from aior.data.kestrelwood import road_network

N = road_network()
west = {n for n in N.nodes if N.xy[n][0] < 150}
east = {n for n in N.nodes if N.xy[n][0] > 200}
G = nx.DiGraph()
for a in N.arcs:
    G.add_edge(*a, capacity=N.cap[a])
for w in west:
    G.add_edge("s", w)            # no capacity attribute: unlimited
for k in east:
    G.add_edge(k, "t")
value, _ = nx.maximum_flow(G, "s", "t")
cut, (S, T) = nx.minimum_cut(G, "s", "t")

# certificate: capacity of the arcs from S to T, summed from the data
cut_arcs = [(u, v) for u, v in G.edges if u in S and v in T]
check = sum(N.cap[u, v] for u, v in cut_arcs)

# the same max flow as an LP: maximize the flow on the arcs into t
E = list(G.edges)
row = {n: i for i, n in enumerate(G.nodes)}
A = np.zeros((len(G), len(E)))
for j, (u, v) in enumerate(E):
    A[row[u], j], A[row[v], j] = 1, -1
inner = [row[n] for n in G.nodes if n not in ("s", "t")]
c = [-1.0 if v == "t" else 0.0 for _, v in E]
res = linprog(c, A_eq=A[inner], b_eq=np.zeros(len(inner)),
              bounds=[(0, G[u][v].get("capacity")) for u, v in E],
              method="highs")
need = -sum(N.b[k] for k in east if N.b[k] < 0)
print(f"west: {len(west)} locations; east: {len(east)} locations "
      f"with customer demand {need:,} units")
print(f"max flow NetworkX {value:,}   LP {-res.fun:,.0f}")
print(f"min cut: {len(cut_arcs)} arcs, capacity {cut:,}, "
      f"recomputed {check:,}")
print(textwrap.fill("cut arcs: " + ", ".join(
    f"{u}->{v}" for u, v in sorted(cut_arcs)), 68,
    subsequent_indent="  "))
