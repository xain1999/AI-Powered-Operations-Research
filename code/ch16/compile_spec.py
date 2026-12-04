"""Chapter 16: compile the JSON specifications of Chapter 3 into
Pyomo models, and show what the compiler refuses."""
import json
import runpy
from pathlib import Path

import pyomo.environ as pyo

from aior import diagnose as dg
from aior.spec import check_spec, parse_spec
from aior.spec.compile import SpecError, compile_spec

REQUIREMENTS = runpy.run_path("ch03/requirements.py")["REQUIREMENTS"]

DATA = {"sets": {"P": ["B", "H"], "R": ["m", "a"]},
        "params": {"c": {"B": 40.0, "H": 60.0},
                   "a": {("m", "B"): 1.0, ("m", "H"): 2.0,
                         ("a", "B"): 1.0, ("a", "H"): 1.0},
                   "u": {"m": 100.0, "a": 80.0},
                   "d": {"B": 50.0, "H": 30.0}}}

for name in ("b", "a"):
    text = Path(f"ch03/exhibit_draft_{name}.json").read_text()
    spec = parse_spec(text)
    errors = [f for f in check_spec(spec, REQUIREMENTS)
              if f.level == "error"]
    print(f"draft {name.upper()}: {len(errors)} errors from the "
          "Chapter 3 checks")
    try:
        m = compile_spec(spec, DATA)
    except SpecError as e:
        print(f"  compiler: {e}")
        continue
    rep = dg.solve(m)
    x = {k: pyo.value(v) for k, v in m.x.items()}
    print(f"  compiled and solved: {rep.status}, {rep.objective:,.1f} "
          f"USD/week, x = {x}")

base = json.loads(Path("ch03/exhibit_draft_b.json").read_text())
for expr in ["__import__('os').system('rm -rf ~')",
             "x[p] * x[p] <= d[p]",
             "sum(q in P: x[q]) <= 80",
             "x[p] <= e[p]"]:
    spec = parse_spec(json.dumps(base))
    spec.constraints[1].expression = expr
    try:
        compile_spec(spec, DATA)
        print(f"{expr!r}: compiled")
    except SpecError as e:
        print(f"{expr!r}: refused, {e}")
