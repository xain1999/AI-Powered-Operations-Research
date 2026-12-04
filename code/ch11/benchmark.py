"""Sections 11.5-11.6 -- heuristics against exact optima on delivery
clusters of 20 to 100 customers. Stochastic methods: 10 seeds each;
multistart 2-opt gets the same wall-clock time as annealing on each
run. Every tour is checked. Writes tab_bench.tex."""
import time
from pathlib import Path

import numpy as np

from aior.data.kestrelwood import delivery_cluster
from aior.models import tsp
from aior.verify.tour_checks import check

SEEDS = range(10)
rows = []
for n in (20, 40, 60, 80, 100):
    C = delivery_cluster(n=n)
    D, N = C.D, n + 1
    t0 = time.perf_counter()
    opt, best_tour, cuts = tsp.exact(D)
    t_exact = time.perf_counter() - t0

    def gap(tour, D=D, N=N, opt=opt):
        assert check(tour, N) == [], check(tour, N)
        g = 100 * (tsp.length(D, tour) / opt - 1)
        return 0.0 if abs(g) < 0.005 else g    # no "-0.00"

    nn = tsp.nearest_neighbor(D)
    g_nn, g_2 = gap(nn), gap(tsp.two_opt(D, nn))
    sa, ms = [], []
    for s in SEEDS:
        t1 = time.perf_counter()
        sa.append(gap(tsp.anneal(D, nn, np.random.default_rng(s),
                                 100_000)))
        budget = time.perf_counter() - t1
        ms.append(gap(tsp.multistart(D, np.random.default_rng(s),
                                     budget)))
    print(f"n={n:3d} opt {opt:8.2f} km ({t_exact:5.2f} s, {cuts} cuts)"
          f"  NN {g_nn:5.2f}%  2-opt {g_2:5.2f}%  SA mean "
          f"{np.mean(sa):5.2f}% [{min(sa):.2f}, {max(sa):.2f}]  MS mean"
          f" {np.mean(ms):5.2f}% [{min(ms):.2f}, {max(ms):.2f}]")
    rows.append(f"{n} & {opt:.1f} & {t_exact:.2f} & {g_nn:.1f} & "
                f"{g_2:.1f} & {np.mean(sa):.2f} & {min(sa):.2f} & "
                f"{max(sa):.2f} & {np.mean(ms):.2f} & {min(ms):.2f} & "
                f"{max(ms):.2f}\\\\\n")
(Path(__file__).parent / "tab_bench.tex").write_text("".join(rows))
