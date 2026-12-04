"""Listing 4.2 -- checking the written model before any solver runs:
the structural checks of Chapter 3 plus dimensional analysis. The
draft objective is a constructed AI exhibit (holding term without
the period length)."""
import json
from pathlib import Path

from aior.spec import check_spec, parse_spec
from aior.spec.units_check import check_units
from requirements4 import REQUIREMENTS

here = Path(__file__).parent
correct = (here / "plan_spec.json").read_text()
draft = json.loads(correct)
draft["objective"]["expression"] = (
    "sum(t in T: sum(p in P: c[p] * s[p,t] - h[p] * I[p,t])"
    " - sum(r in R: k[r] * v[r,t]))")

for name, text in [("draft", json.dumps(draft)), ("model", correct)]:
    spec = parse_spec(text)
    findings = check_spec(spec, REQUIREMENTS) + check_units(spec)
    errors = [f for f in findings if f.level == "error"]
    print(f"{name}: {len(spec.constraints)} constraints, "
          f"{len(errors)} errors")
    for f in errors:
        print(f"  [{f.check}] {f.message}")
