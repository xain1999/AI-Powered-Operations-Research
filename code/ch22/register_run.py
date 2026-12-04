"""Chapter 22: the example risk register, checked and ranked."""
from pathlib import Path

from aior.risk import register as rg

rows = rg.load(Path("templates/risk_register.v1.csv"))
bad = rg.problems(rows, Path("."))
print(f"{len(rows)} risks; problems: {len(bad)}")
for b in bad:
    print("  -", b)
with open("ch22/tab_register.tex", "w") as fh:
    for r in rg.ranked(rows):
        fh.write(f"{r['id']} & {r['risk']} & {r['mode'] or '--'} & "
                 f"{r['likelihood'][0].upper()}/"
                 f"{r['impact'][0].upper()} & "
                 f"\\path{{{r['check']}}} & {r['owner']}\\\\\n")
