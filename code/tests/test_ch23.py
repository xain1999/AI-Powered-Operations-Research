"""Chapter 23: the map cites only verified references, and a
first-order LP solution is checked rather than trusted."""
from pathlib import Path

import numpy as np

from aior import outlook as ol

ROOT = Path(__file__).parents[1]
BIB = (ROOT.parent / "references.bib").read_text()


def test_map_cites_only_verified_references():
    assert ol.map_problems(ROOT / "ch23" / "map.csv", BIB) == []


def test_unverified_entry_is_flagged(tmp_path):
    bib = "@misc{a,\n  title = {A},\n  verified = {x}\n}\n" \
          "@misc{b,\n  title = {B}\n}\n"
    assert ol.bib_status(bib) == {"a": True, "b": False}
    f = tmp_path / "m.csv"
    f.write_text("item,level,evidence,refs,would_move\n"
                 "X,emerging,e,a b,\n")
    found = ol.map_problems(f, bib)
    assert any("b not verified" in p for p in found)
    assert any("no test that would move it" in p for p in found)


def test_residuals_of_an_empty_plan():
    P = ol.transport(5, 7)
    r = ol.residuals(P, np.zeros((5, 7)))
    assert r["demand"] == P.demand.max() and r["cost"] == 0.0


def test_first_order_plan_is_close_but_not_exact():
    P = ol.transport(40, 50)
    _, _, xs = ol.solve(P, "simplex")
    _, _, xp = ol.solve(P, "pdlp")
    rs, rp = ol.residuals(P, xs), ol.residuals(P, xp)
    assert rs["supply"] < 1e-9 and rs["demand"] < 1e-9
    assert rp["supply"] < 1e-3 and rp["demand"] < 1e-3
    assert abs(rp["cost"] - rs["cost"]) < 1e-6 * rs["cost"]
