"""Listing 8.1 -- golden master: fingerprints of every instance in
the book and the optimal values printed for them. Run with --write
only when a change of numbers is intended and explained."""
import json
import sys
from pathlib import Path

from aior.data.kestrelwood import (
    facility_data,
    lot_data,
    plant_data,
    supplier_data,
)
from aior.models import cfl, lotsize, plant_pyomo
from aior.repro import fingerprint

GOLDEN = Path(__file__).parents[1] / "tests" / "golden.json"


def snapshot() -> dict:
    D, F, L = plant_data(), facility_data(), lot_data()
    return {
        "data": {"plant_data": fingerprint(D),
                 "facility_data": fingerprint(F),
                 "lot_data": fingerprint(L),
                 "supplier_data": fingerprint(supplier_data())},
        "optimum": {
            "plant_lp": round(plant_pyomo.solve(D).objective, 4),
            "cfl_milp": round(cfl.solve(cfl.build(F)).objective, 4),
            "lot_cost": round(lotsize.total_cost(
                L, lotsize.solve_kkt(L)), 4)}}


if __name__ == "__main__":
    now = snapshot()
    if "--write" in sys.argv:
        GOLDEN.write_text(json.dumps(now, indent=2) + "\n")
    print(json.dumps(now, indent=2))
