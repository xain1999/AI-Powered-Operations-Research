"""Figure 9.2 -- Gantt chart data for the optimal ft06 schedule."""
from pathlib import Path

from aior.data.kestrelwood import ft06
from aior.models import jobshop
from aior.verify.schedule_checks import check

S = ft06()
r = jobshop.cp_sat(S)
assert r.status == "OPTIMAL" and not check(S, r.start, r.makespan)
with open(Path(__file__).parent / "gantt_ft06.tex", "w") as fh:
    for (j, k), s in sorted(r.start.items()):
        mach, d = S.jobs[j][k]
        shade, ink = 10 + 13 * j, "white" if j >= 3 else "black"
        fh.write(f"\\draw[fill=black!{shade}] ({s / 5:.2f},{-mach})"
                 f" rectangle ({(s + d) / 5:.2f},{-mach - 0.7});\n")
        x, y = (s + d / 2) / 5, -mach - 0.35
        small = "\\fontsize{7}{7}\\selectfont"     # KDP minimum 7 pt
        fh.write(f"\\node[font={small}, text={ink}] at "
                 f"({x:.2f},{y}) {{{j + 1}}};\n")
print(f"makespan {r.makespan:g}, {len(r.start)} operations written")
