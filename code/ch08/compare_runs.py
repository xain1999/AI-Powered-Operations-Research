"""Section 8.7 -- which numbers reproduce? Two complete runs of
ch06/strength.py on the same machine, compared field by field."""
from pathlib import Path

RUNS = Path(__file__).parent / "runs"


def parse(name: str) -> dict[tuple[str, str], dict[str, float]]:
    rows = {}
    for line in (RUNS / name).read_text().splitlines():
        w = line.split()     # size form root gap X% nodes N T s status
        rows[w[0], w[1]] = {"root gap": float(w[4].rstrip("%")),
                            "nodes": float(w[6]),
                            "time": float(w[7])}
    return rows


a, b = parse("strength_run1.out"), parse("strength_run2.out")
for field in ("root gap", "nodes", "time"):
    same = sum(a[k][field] == b[k][field] for k in a)
    print(f"{field:8}: identical in {same} of {len(a)} rows")
slow = [k for k in a if a[k]["time"] >= 1.0]
rel = max(abs(a[k]["time"] - b[k]["time"]) / a[k]["time"]
          for k in slow)
print(f"time    : largest change {rel:.0%} among the {len(slow)} rows "
      "that took at least 1 s")
