"""Chapter 21: the comparison log of the project. Every step is run
again here and judged by checks that share no code with it."""
from collections import Counter
from pathlib import Path

from draft_model import draft

from aior import diagnose as dg
from aior.agent.loop import NUMBER, ungrounded
from aior.llm.base import system, user
from aior.llm.scripted import ScriptedClient
from aior.models import procure
from aior.project import intake as ik
from aior.project import report as rp
from aior.verify import procure_checks as pc

rows: list[tuple[str, str, str, str]] = []   # step, by, check, finding
R = ik.read_raw(Path("ch21/raw"))

# the requirements list: numbers it uses that the request and the
# files do not contain were invented
brief = Path("ch21/brief.md").read_text()
given = [float(x.replace(",", "")) for x in NUMBER.findall(brief)]
given += [float(v) for r in R["demand"] + R["quotes"] + R["suppliers"]
          + R["items"] + R["transit"] for v in r.values()
          if isinstance(v, int | float)]
reply = ScriptedClient([Path("ch21/requirements_ai.txt").read_text()])
reqs = reply.chat([user(brief)]).text
new = ungrounded(reqs, given)
rows.append(("requirements", "AI draft", "number check, review",
             f"numbers not in the request or files: {', '.join(new)} "
             "(A1, moved to the questions)"))
print("requirements: numbers not in the request or files:", *new)
found = ik.validate(R)
kinds = ", ".join(f"{n} {k}" for k, n in
                  Counter(x.check for x in found).items())
rows.append(("raw files", "planners", "validation",
             f"{len(found)} issues ({kinds}) from 3 defects"))
D, log = ik.clean(R)
again = ik.validate(ik.to_raw(D)) + ik.screen(D)
rows.append(("cleaning rules", "analyst", "validation, screens",
             f"{len(log)} changes logged, {len(again)} issues"))

for v, who in ((1, "AI draft"), (2, "AI, corrected")):
    m = draft(D, v)
    rep = dg.solve(m, time_limit=300, mip_gap=1e-6)
    P = procure.plan_of(m)
    chk = pc.check(D, P.orders)
    gap = chk.cost - rep.objective
    note = (f"reports {rep.objective:,.2f}, checker {chk.cost:,.2f}"
            + (f" ({gap:+,.2f})" if abs(gap) > 0.005 else "")
            + f", {len(chk.violations)} violations")
    rows.append((f"model v{v}", who, "checker", note))
    print(f"model v{v} [{who}]: {rep.status}\n    {note}")
    for x in chk.violations:
        print("   ", x)
    if v == 1:
        for (i, s, t, k), x in m.q.items():
            q = x.value or 0.0
            if q > 0.5 and q < D.tiers[s, i][k][0]:
                print(f"    {i} {s} week {t}: {q:,.0f} units priced "
                      f"at {D.tiers[s, i][k][1]:.2f} (tier from "
                      f"{D.tiers[s, i][k][0]:,.0f}), list "
                      f"{pc.price(D, s, i, q):.2f}")

ref = rp.option(D, "reference")
rows.append(("reference", "analyst", "checker",
             f"{ref.cost:,.2f}, equal to v2, DP agrees on small cases"))
opts = rp.options(D)
rows.append(("protection", "analyst", "loss simulation",
             f"largest stock-out {opts[2].short:,.0f} units "
             f"(cheapest plan {opts[0].short:,.0f})"))

fe = rp.forecast_error(D, opts[0].orders)
known = rp.facts(opts, fe)
ai = ScriptedClient([Path("ch21/summary_ai.txt").read_text()])
text = ai.chat([system("Summarize for the plant manager."),
                user(rp.render(D, opts, fe))]).text
issues = rp.lint(text, known)
rows.append(("summary v1", "AI draft", "lint, review",
             ", ".join(issues) + ", review: claims the plan stays "
             "above safety stock in most scenarios"))
mine = Path("ch21/summary.txt").read_text()
rows.append(("summary v2", "analyst", "lint",
             f"{len(rp.lint(mine, known))} issues"))
print("summary v1 lint:", *issues, sep="\n    ")
for name, body in (("summary_ai", text), ("summary", mine)):
    Path(f"ch21/{name}.tex").write_text(body.replace("%", r"\%"))
print("summary v2 lint:", len(rp.lint(mine, known)), "issues")

with open("ch21/tab_log.tex", "w") as fh:
    for step, who, check, note in rows:
        note = note.replace("%", r"\%")
        fh.write(f"{step} & {who} & {check} & {note}\\\\\n")
