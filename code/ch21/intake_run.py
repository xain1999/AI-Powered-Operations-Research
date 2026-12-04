"""Chapter 21: the files as received, the validation report, the
cleaning log, and the checks again on the clean data."""
from pathlib import Path

from aior.project import intake as ik

RAW = Path("ch21/raw")
ik.write_raw(RAW)
R = ik.read_raw(RAW)
found = ik.validate(R)
print(f"validation of the raw files: {len(found)} issues")
for x in found:
    print(f"  {x.check:9s}{x.where:26s}{x.detail}")
D, log = ik.clean(R)
print(f"cleaning: {len(log)} changes")
for line in log:
    print(" ", line)
again = ik.validate(ik.to_raw(D)) + ik.screen(D)
print(f"validation and screens on the clean data: {len(again)} issues")
