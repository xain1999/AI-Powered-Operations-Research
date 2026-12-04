"""Chapter 23: the three-level map, checked against the bibliography
and written as a table."""
import csv
from pathlib import Path

from aior.outlook import map_problems

bib = Path("../references.bib").read_text()
bad = map_problems(Path("ch23/map.csv"), bib)
with open("ch23/map.csv", newline="") as fh:
    rows = list(csv.DictReader(fh))
refs = {k for r in rows for k in r["refs"].split()}
print(f"{len(rows)} entries, {len(refs)} distinct references; "
      f"problems: {len(bad)}")
for b in bad:
    print("  -", b)
with open("ch23/tab_map.tex", "w") as fh:
    for r in rows:
        cites = ", ".join(r["refs"].split())
        cite = f" \\citep{{{cites}}}" if cites else ""
        move = r["would_move"] or "--"
        line = (f"{r['item']} & {r['level']} & {r['evidence']}{cite}"
                f" & {move}\\\\\n")
        fh.write(line.replace("%", r"\%"))
