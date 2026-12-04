"""Chapter 22: the release record of the Chapter 21 plan, as first
submitted and as signed."""
import hashlib
from dataclasses import replace
from pathlib import Path

from aior.project import intake as ik
from aior.risk.release import Check, Release, blockers

D, _ = ik.clean(ik.read_raw(Path("ch21/raw")))
first = Release(
    model="casting orders (Model 21.1)", version="1.0",
    data_hash=hashlib.sha256(repr(D).encode()).hexdigest()[:12],
    author="analyst", approver="analyst",
    checks=(Check("data validation", True, "ch21/intake_run.py"),
            Check("independent checker", True, "ch21/workflow.py"),
            Check("tests", True, "tests/test_ch21.py")),
    ai_drafted=("requirements list", "model code", "report summary"),
    ai_checked={"model code": "independent checker",
                "report summary": "summary lint"})
print("first submission:")
for b in blockers(first):
    print("  -", b)
signed = replace(
    first, approver="second modeler",
    checks=(*first.checks,
            Check("known solution or bound", True,
                  "tests/test_ch21.py (dynamic program)"),
            Check("summary lint", True, "ch21/workflow.py"),
            Check("number check and review", True,
                  "ch21/workflow.py")),
    ai_checked={**first.ai_checked,
                "requirements list": "number check and review"},
    limitations=("no reaction to a lost delivery is modelled",
                 "two forecast values are corrected guesses",
                 "plan to be solved again each week"))
print(f"second submission: {len(blockers(signed))} blockers")
print(f"  data {signed.data_hash}, approver {signed.approver}")
