"""Chapter 18: the comparison log. Each step of building the plan is
run again here and judged by the same independent checker."""
from collections import Counter
from dataclasses import replace

from draft_model import draft

from aior import diagnose as dg
from aior.data.kestrelwood import SupplyData, supply_network
from aior.models import supply
from aior.verify import supply_checks as sc

S = supply_network()
rows = []
KIND = {"trucks": "fractional trucks", "stock": "stock below safety",
        "end": "end stock short", "lane": "overloaded lanes",
        "plant": "plant", "region": "demand", "p": "sign", "q": "sign",
        "n": "sign", "y": "sign"}
KIND |= {j: "DC capacity" for j in S.dcs}


def log(step: str, who: str, m, note: str = "") -> None:
    rep = dg.solve(m, time_limit=300, mip_gap=1e-6)
    if rep.objective is None:
        rows.append((step, who, rep.status, "--", "--", note))
        print(f"{step} [{who}]: {rep.status}, {note}")
        return
    plan = supply.plan_of(m)
    bad = sc.feasibility(S, plan)
    kinds = Counter(KIND[b.split()[0]] for b in bad)
    summary = ", ".join(f"{n} {k}" for k, n in kinds.items())
    rows.append((step, who, rep.status, f"{rep.objective:,.0f}",
                 str(len(bad)), note or summary))
    made = sum(plan.p.values())
    print(f"{step} [{who}]: {rep.status}, reported cost "
          f"{rep.objective:,.2f}, {made:,.0f} pallets produced, "
          f"checker {len(bad)} violations"
          + (f" ({summary})" if bad else ""))
    for kind in kinds:
        first = next(b for b in bad if KIND[b.split()[0]] == kind)
        print(f"    e.g. {first}")


# 1. the first data set: starting stock and stock in transit too low
first = replace(S, init={k: (30.0 if k[0] == "S" else 15.0)
                         for k in S.init},
                transit={k: (20.0 if k[0] == "S" else 10.0)
                         for k in S.transit})
m = supply.build(first, integer_trucks=False)
found = dg.iis(m)
weeks = sorted({x.rstrip("]").split(",")[-1] for x in found})
rows_note = (f"IIS: {sum(x.startswith('bal') for x in found)} stock "
             f"balances, {sum(x.startswith('serve') for x in found)} "
             f"demand rows, weeks in the IIS: {', '.join(weeks)}")
log("first data", "analyst", supply.build(first), rows_note)

# 2-4. the assistant's draft and its corrections
for v, who, note in ((1, "AI draft", ""), (2, "AI, corrected", ""),
                     (3, "AI, corrected", "")):
    log(f"draft v{v}", who, draft(S, v), note)

# 5. the reference model, and its known solution on a tiny instance
log("reference", "analyst", supply.build(S))
tiny = SupplyData(["S"], ["K"], ["D"], ["R"], [1, 2],
                  {"K": (0.0, 0.0), "D": (0.0, 0.0), "R": (0.0, 0.0)},
                  {"K": 100.0}, {("S", "K"): 100.0}, {"D": 100.0},
                  {"D": 100.0}, {"S": 2.0}, 24.0, {("K", "D"): 500.0},
                  {("D", "R"): 10.0}, {("S", "R", 1): 10,
                                       ("S", "R", 2): 30},
                  {("S", "D"): 5.0}, {("S", "D"): 20.0},
                  {("S", "D"): 5.0})
r = dg.solve(supply.build(tiny))
print(f"tiny instance: {r.objective:,.2f} USD (by hand: 4,970.00)")

with open("ch18/tab_log.tex", "w") as fh:
    for step, who, status, cost, nbad, note in rows:
        note = note.replace("_", r"\_").replace("<", "$<$")
        fh.write(f"{step} & {who} & {status} & {cost} & {nbad} & "
                 f"{note}\\\\\n")
