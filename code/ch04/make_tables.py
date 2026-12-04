"""Write the Chapter 4 data tables as LaTeX fragments, so the numbers
printed in the book come straight from the generator."""
from pathlib import Path

from aior.data.kestrelwood import (DICTIONARY, PRODUCTS, RESOURCES,
                                   plant_data)

D = plant_data()
out = Path(__file__).parent
NAMES = {"B": "Bracket", "H": "Housing", "F": "Flange",
         "C": "Coupling", "m": "Machining", "a": "Assembly",
         "f": "Finishing"}


def tex_unit(u: str) -> str:
    u = u.replace("*", r"$\cdot$")
    return u.replace("m2", r"m\textsuperscript{2}")


rows = [rf"\texttt{{{s}}} & {m} & {tex_unit(u)}\\" for s, m, u in
        DICTIONARY]
(out / "tab_dictionary.tex").write_text("\n".join(rows) + "\n")

rows = []
for p in PRODUCTS:
    hours = " & ".join(f"{D.a[r, p]:g}" for r in RESOURCES)
    dem = " & ".join(str(D.d[p, t]) for t in D.weeks)
    rows.append(f"{NAMES[p]} ({p}) & {D.c[p]:g} & {D.h[p]:g} & "
                f"{D.b[p]:g} & {D.I0[p]} & {hours} & {dem}\\\\")
(out / "tab_products.tex").write_text("\n".join(rows) + "\n")

rows = []
for r in RESOURCES:
    reg = " & ".join(f"{D.u[r, t]:g}" for t in D.weeks)
    rows.append(f"{NAMES[r]} ({r}) & {reg} & {D.o[r]:g} & "
                f"{D.k[r]:g}\\\\")
(out / "tab_resources.tex").write_text("\n".join(rows) + "\n")
print("tables written, demand B:", [D.d["B", t] for t in D.weeks])

from requirements4 import REQUIREMENTS  # noqa: E402

rows = [rf"{k} & {v}\\" for k, v in REQUIREMENTS.items()]
(out / "tab_requirements.tex").write_text("\n".join(rows) + "\n")
