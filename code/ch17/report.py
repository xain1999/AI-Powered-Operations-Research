"""Chapter 17: write the recommendation report for the second shift,
check two summaries against the analysis, and write the data for the
figures."""
import textwrap
from pathlib import Path

import numpy as np

from aior.agent.planning import Scenario
from aior.data.kestrelwood import plant_data
from aior.dss import solve_view
from aior.dss.report import analyze, lint_summary, render

D = plant_data()
sc = Scenario(shift_weeks=[2, 3], shift_cost=1200.0)
a = analyze(D, sc, "second machining shift in weeks 2 and 3")
Path("ch17/report_shift.md").write_text(render(a, D))

AI = Path("ch17/summary_ai.txt").read_text()       # constructed
OURS = ("Running the second shift in weeks 2 and 3 raises net "
        f"contribution by {a.gain:,.2f} USD in the planning case, and "
        f"by between {np.percentile(a.gains, 5):,.0f} and "
        f"{np.percentile(a.gains, 95):,.0f} USD in 90% of demand "
        "scenarios. This assumes the shift costs "
        f"{sc.shift_cost:,.0f} USD a week; above "
        f"{a.breakeven:,.0f} USD it does not pay.")
print("generated summary:")
for line in textwrap.wrap(OURS, 66):
    print("  " + line)
for name, text in (("AI draft", AI), ("generated", OURS)):
    issues = lint_summary(text, a)
    print(f"{name}: {len(issues)} issues")
    for i in issues:
        print(f"  - {i}")

# figure data: (a) the drafted bar chart, (b) the gain distribution
base = solve_view(D, Scenario())
with open("ch17/bars.dat", "w") as fh:
    fh.write("x label net\n")
    fh.write(f"0 {{no shift}} {base.net:.2f}\n")
    fh.write(f"1 {{shift}} {a.view.net:.2f}\n")
counts, edges = np.histogram(a.gains, bins=np.arange(150, 451, 20))
with open("ch17/gains.dat", "w") as fh:
    fh.write("left count\n")
    for c, e in zip(counts, edges[:-1], strict=True):
        fh.write(f"{e:.0f} {c}\n")
    fh.write(f"{edges[-1]:.0f} 0\n")
lo, mid, hi = np.percentile(a.gains, [5, 50, 95])
print(f"gain over {len(a.gains)} scenarios: 5% {lo:.1f}, median "
      f"{mid:.1f}, 95% {hi:.1f}, min {a.gains.min():.1f}, "
      f"max {a.gains.max():.1f} USD")

floor = 23200.0                     # value axis start of panel (a)
ratio = (a.view.net - floor) / (base.net - floor)
print(f"panel (a): bars {ratio:.1f} times as tall for a "
      f"{100 * (a.view.net / base.net - 1):.2f}% difference")
