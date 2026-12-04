"""Section 10.3 -- the same min-cost flow solved as an LP (HiGHS) and
by NetworkX's network simplex, on networks of growing size (road
capacities scaled with the number of customers). Writes
tab_methods.tex and the flow map of Figure 10.2. Times: one run."""
import time
from pathlib import Path

from aior.data.kestrelwood import road_network
from aior.models import netflow
from aior.verify.flow_checks import check, negative_cycle

OUT = Path(__file__).parent
rows = []
for n in (40, 400, 1500):
    N = road_network(n_customers=n, cap_scale=n / 40)
    res = []
    for solve in (netflow.lp, netflow.network_simplex):
        t0 = time.perf_counter()
        r = solve(N)
        res.append((r, time.perf_counter() - t0))
    (a, ta), (b, tb) = res
    frac = sum(abs(x - round(x)) > 1e-6 for x in a.flow.values())
    ok = all(not check(N, r.flow) and negative_cycle(N, r.flow) is None
             for r in (a, b))
    print(f"{len(N.nodes):5d} nodes {len(N.arcs):6d} arcs  LP "
          f"{a.cost:12,.2f} ({ta:5.2f} s)  NetworkX {b.cost:12,.2f} "
          f"({tb:5.2f} s)  fractional LP flows {frac}  "
          f"certified {ok}")
    rows.append(f"{len(N.nodes):,} & {len(N.arcs):,} & {a.cost:,.2f} & "
                f"{b.cost:,.2f} & {frac} & {ta:.2f} & {tb:.2f}\\\\\n")
    if n == 40:
        flow40, N40 = a.flow, N
(OUT / "tab_methods.tex").write_text("".join(rows))

with open(OUT / "flowmap.tex", "w") as fh:      # Figure 10.2
    done = set()
    for (u, v) in N40.arcs:
        if (v, u) in done:
            continue
        done.add((u, v))
        x = max(flow40[u, v], flow40[v, u])
        (x1, y1), (x2, y2) = N40.xy[u], N40.xy[v]
        # print needs lines of at least 0.75 pt (KDP)
        style = (f"line width={0.9 + 2.0 * x / 4000:.2f}pt, black"
                 if x > 0.5 else "grey40, line width=0.75pt")
        if any(flow40[e] >= N40.cap[e] - 0.5 for e in ((u, v), (v, u))):
            style += ", dashed"                   # road at capacity
        fh.write(f"\\draw[{style}] ({x1 / 30:.2f},{y1 / 30:.2f}) -- "
                 f"({x2 / 30:.2f},{y2 / 30:.2f});\n")
    for n in N40.nodes:
        x, y = N40.xy[n]
        shape = "fill=black, minimum size=5pt, rectangle" \
            if N40.b[n] > 0 else "fill=white, draw, minimum size=3pt"
        fh.write(f"\\node[{shape}, inner sep=0pt, circle] at "
                 f"({x / 30:.2f},{y / 30:.2f}) {{}};\n")
