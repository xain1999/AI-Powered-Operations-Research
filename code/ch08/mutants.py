"""Listing 8.6 -- who tests the tests? Plant small bugs (mutants) in
Model 4.1's code and count which checks notice each one."""
import types
from dataclasses import replace
from pathlib import Path

from hypothesis import given, settings

from aior.data.kestrelwood import PlantData, plant_data
from aior.models import plant_pulp
from aior.verify.plant_checks import dual_certificate, feasibility
from tests.strategies import plants, plants_wide

SRC = (Path(__file__).parents[1] / "aior/models/plant_pyomo.py"
       ).read_text()
SRC = SRC.replace("from ..data.", "from aior.data.").replace(
    "from .solution", "from aior.models.solution")
MUTANTS = {   # name: (original text, mutated text)
    "M1 drop I0 in balance": ("rhs = -D.I0[p] if", "rhs = 0 if"),
    "M2 drop overtime in capacity": ("- m.v[r, t]\n", "\n"),
    "M3 drop contract minimum": (">= D.l[p, t]", ">= 0"),
    "M4 holding cost sign": ("- D.h[p] * D.delta",
                             "+ D.h[p] * D.delta"),
    "M5 drop end-stock rule": (">= D.I0[p])", ">= 0)"),
    "M6 space uses production": ("D.b[p] * m.I[p, t]",
                                 "D.b[p] * m.x[p, t]"),
    "M7 double overtime limit": ("<= D.o[r])", "<= 2 * D.o[r])"),
}
TINY = PlantData(weeks=[1], c={"H": 60.0}, h={"H": 1.5},
                 b={"H": 0.12}, a={("m", "H"): 2.0},
                 u={("m", 1): 100.0}, o={"m": 20.0}, k={"m": 45.0},
                 d={("H", 1): 60}, l={("H", 1): 10}, I0={"H": 10},
                 W=1000.0)


def load(src: str) -> types.ModuleType:
    mod = types.ModuleType("mutant")   # our own source, not AI output
    exec(compile(src, "mutant", "exec"), mod.__dict__)
    return mod


def checks(solve) -> dict[str, bool]:
    """True means the check passed (did not notice anything)."""
    D = plant_data()
    def known():
        return all(abs(solve(replace(TINY, k={"m": k})).objective - v)
                   < 1e-6 for k, v in ((45.0, 2985.0), (25.0, 3085.0)))
    def cross():
        return abs(solve(D).objective
                   - plant_pulp.solve(D).objective) < 1e-6
    def feasible():
        return feasibility(D, solve(D)) == []
    def certificate():
        c = dual_certificate(D, solve(D))
        return (c["dual_sign_errors"] == 0
                and abs(c["dual_objective"] - c["primal_objective"])
                < 1e-6)
    def prop(strategy):
        @settings(max_examples=25, derandomize=True, database=None,
                  deadline=None)
        @given(strategy)
        def holds(Dr):
            sol = solve(Dr)
            assert feasibility(Dr, sol) == []
            assert abs(sol.objective
                       - plant_pulp.solve(Dr).objective) < 1e-6
        holds()
        return True
    out = {}
    for name, f in [("K", known), ("X", cross), ("F", feasible),
                    ("D", certificate), ("P", lambda: prop(plants)),
                    ("W", lambda: prop(plants_wide()))]:
        try:
            out[name] = bool(f())
        except Exception:                 # crash or failed property
            out[name] = False
    return out


print("K known solution  X cross-library  F feasibility")
print("D dual certificate  P/W properties on narrow/wide instances")
print(f"{'mutant':29} K X F D P W  without W  with W")
for name, (old, new) in ({"M0 original": ("", "")} | MUTANTS).items():
    assert old in SRC and (not old or SRC.count(old) == 1), name
    res = checks(load(SRC.replace(old, new, 1) if old else SRC).solve)
    marks = " ".join("." if ok else "x" for ok in res.values())
    narrow = all(ok for k, ok in res.items() if k != "W")
    words = [("passes" if ok else "FAILS") if name.startswith("M0")
             else ("SURVIVES" if ok else "killed")
             for ok in (narrow, all(res.values()))]
    print(f"{name:29} {marks}  {words[0]:9}  {words[1]}")
