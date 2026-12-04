"""Chapter 22: the failure modes of the book's AI drafts, by mode, with
the checks that caught them."""
from aior.risk import catalog as cg

modes = cg.by_mode()
n = sum(len(v) for v in modes.values())
print(f"{len(cg.EXHIBITS)} Faulty Drafts, {n} errors by mode, "
      f"{len({e.caught_by for e in cg.EXHIBITS})} kinds of check")
for m, (name, _) in cg.MODES.items():
    chs = ", ".join(str(c) for c in sorted(
        {e.chapter for e in modes.get(m, [])}))
    print(f"  {m} {name:28s} {len(modes.get(m, [])):2d}  ch. {chs}")
blind = cg.objective_blind()
print("same objective as the correct model: chapters",
      ", ".join(str(e.chapter) for e in blind))

with open("ch22/tab_catalog.tex", "w") as fh:
    for m, (name, what) in cg.MODES.items():
        ex = modes.get(m, [])
        chs = ", ".join(str(c) for c in sorted({e.chapter for e in ex}))
        checks = ", ".join(sorted({e.caught_by for e in ex}))
        fh.write(f"{m} & {name} & {what} & {chs} & {checks}\\\\\n")
