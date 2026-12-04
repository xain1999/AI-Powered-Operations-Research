"""Section 10.3 -- NetworkX's network simplex with integer costs, with
the same integers stored as floats, and with costs in dollars. Each
run gets 20 s in a separate process."""
import multiprocessing as mp
import time

import networkx as nx

from aior.data.kestrelwood import road_network


def run(scale, as_float, q):
    N = road_network()
    G = nx.DiGraph()
    for n in N.nodes:
        G.add_node(n, demand=-N.b[n])
    for a in N.arcs:
        w = N.cost[a] / scale
        G.add_edge(*a, weight=float(w) if as_float else int(w),
                   capacity=N.cap[a])
    t0 = time.perf_counter()
    c, _ = nx.network_simplex(G)
    q.put((c * scale / 100, time.perf_counter() - t0))


cases = [("cents as int", 1, False), ("cents as float", 1, True),
         ("dollars as float", 100, True)]
for label, scale, as_float in cases:
    q = mp.Queue()
    p = mp.Process(target=run, args=(scale, as_float, q))
    p.start()
    p.join(20)
    if p.is_alive():
        p.terminate()
        print(f"{label:17}: no result after 20 s, stopped")
    else:
        cost, sec = q.get()
        print(f"{label:17}: cost {cost:,.2f} USD in {sec:.2f} s")
