"""Tests for units, dimensional analysis and the Plant 1 data
(Chapter 4)."""
import json
import subprocess
import sys
from pathlib import Path

from aior.data.kestrelwood import plant_data
from aior.spec import parse_spec
from aior.spec.units_check import check_units
from aior.units import Unit, parse_unit

ROOT = Path(__file__).resolve().parents[1]
SPEC = (ROOT / "ch04" / "plan_spec.json").read_text()


def test_units_multiply_and_divide():
    assert parse_unit("h/unit") * parse_unit("unit") == parse_unit("h")
    assert parse_unit("USD/(unit*week)") * parse_unit("unit") \
        * parse_unit("week") == parse_unit("USD")
    assert parse_unit("units/hours") == parse_unit("unit/h")
    assert parse_unit("1/week") == Unit({"week": -1})


def test_plan_model_is_dimensionally_consistent():
    assert check_units(parse_spec(SPEC)) == []


def _with(path, value):
    data = json.loads(SPEC)
    node = data
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value
    return parse_spec(json.dumps(data))


def test_mismatched_addition_is_found():
    spec = _with(["constraints", 0, "expression"],
                 "sum(p in P: a[r,p] * x[p,t]) <= u[r,t] + x[p,t]")
    assert any("adds" in f.message for f in check_units(spec))


def test_mismatched_comparison_is_found():
    spec = _with(["constraints", 5, "expression"],
                 "sum(p in P: b[p] * I[p,t]) <= I0[p]")
    assert any("compares" in f.message for f in check_units(spec))


def test_objective_unit_must_match_declaration():
    spec = _with(["objective", "unit"], "USD/week")
    assert any("declared" in f.message for f in check_units(spec))


def test_generator_is_deterministic_and_matches_book():
    a, b = plant_data(), plant_data()
    assert a == b
    assert [a.d["B", t] for t in a.weeks] == [51, 61, 64, 67]
    assert a.u["m", 3] == 120.0


def test_tiny_instance_matches_hand_solution():
    out = subprocess.run([sys.executable, "ch04/tiny_instance.py"],
                         cwd=ROOT, capture_output=True, text=True,
                         check=True).stdout
    assert "contribution=2985.0" in out and "contribution=3085.0" in out
