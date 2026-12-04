"""Chapter 22: where every file in the companion repository came
from."""
from pathlib import Path

from aior.risk import provenance as pv

root = Path(".")
found = pv.scan(root)
listed = pv.manifest(root)
third = [r for r in listed.values() if r["origin"] == "third-party"]
print(f"AI-drafted files: {len(found['marked'])} marked in the file, "
      f"{len(found['listed'])} listed in provenance.csv")
print(f"files that look AI-drafted but are neither: "
      f"{len(found['unaccounted'])}")
print(f"third-party files: {len(third)}, licenses: "
      + ", ".join(sorted({r['license'] for r in third})))
print(f"manifest problems: {len(pv.third_party(root))}")
