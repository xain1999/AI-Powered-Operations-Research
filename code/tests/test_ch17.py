"""Chapter 17: the app shows what the core computes, the query
interface refuses what it should, and summaries are checked."""
import json

import numpy as np
import pytest

from aior.agent.planning import Scenario
from aior.data.kestrelwood import plant_data
from aior.dss import solve_view, uncertainty
from aior.dss.query import ask
from aior.dss.report import analyze, lint_summary, render
from aior.llm import ScriptedClient

D = plant_data()


def test_app_shows_the_core_result():
    testing = pytest.importorskip("streamlit.testing.v1")
    at = testing.AppTest.from_file("../app/plan_app.py",
                                   default_timeout=120)
    at.run()
    at.sidebar.multiselect[0].set_value([2, 3]).run()
    want = solve_view(D, Scenario(shift_weeks=[2, 3],
                                  shift_cost=1200.0)).net
    assert at.metric[0].value == f"{want:,.2f}"
    base = solve_view(D, Scenario()).net       # the change shown
    assert at.metric[0].delta.startswith(f"{want - base:+,.2f}")
    assert not at.exception


@pytest.mark.parametrize("reply, status", [
    ({"kind": "out_of_scope"}, "refused"),
    ({"kind": "what_if", "weeks": [6], "demand_factor": 1.1},
     "rephrase"),
    ({"kind": "what_if", "demand_factor": 9.0}, "rephrase"),
    ({"kind": "explain", "topic": "bottleneck"}, "answered")])
def test_query_guardrails(reply, status):
    r = ask("question", ScriptedClient([json.dumps(reply)]), D)
    assert r.status == status


def test_uncertainty_is_reproducible():
    sc = Scenario(shift_weeks=[3], shift_cost=1200.0)
    a = uncertainty(D, sc, n=5, seed=7)
    assert np.array_equal(a, uncertainty(D, sc, n=5, seed=7))


def test_summaries_are_checked_against_the_analysis():
    a = analyze(D, Scenario(shift_weeks=[2, 3], shift_cost=1200.0),
                "shift", n=20)
    assert f"{a.gain:+,.2f}" in render(a, D)
    assert len(lint_summary("Profit will rise by 123.45 USD.", a)) == 5
