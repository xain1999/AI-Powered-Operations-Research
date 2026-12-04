"""Section 8.3 -- check a refactor against the golden master."""
import json
import sys
from pathlib import Path

from aior.data import kestrelwood
from aior.models import cfl
from aior.repro import fingerprint

sys.path.insert(0, str(Path(__file__).parent))
import exhibit_refactor

gold = json.loads((Path(__file__).parents[1] / "tests"
                   / "golden.json").read_text())
old, new = kestrelwood.facility_data(), exhibit_refactor.facility_data()
print("fingerprint  golden", gold["data"]["facility_data"],
      " refactor", fingerprint(new))
for name in ("demand", "cost", "capacity", "fixed"):
    a, b = getattr(old, name), getattr(new, name)
    diff = sum(a[k] != b[k] for k in a)
    print(f"{name:9} {diff:3d} of {len(a):3d} values differ")
s = "W1"
print(f"site {s}: capacity {old.capacity[s]:,.0f} -> "
      f"{new.capacity[s]:,.0f}, fixed cost {old.fixed[s]:,.0f} -> "
      f"{new.fixed[s]:,.0f}")
r = cfl.solve(cfl.build(new))
print(f"optimal cost  golden {gold['optimum']['cfl_milp']:,.2f}  "
      f"refactor {r.objective:,.2f}")
print("open sites after refactor:", r.open_sites)
