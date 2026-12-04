"""Chapter 16: the spec compiler, the grounding check, the approval
gate, argument validation and the sandbox."""
import json
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from pydantic import ValidationError
from scipy.optimize import linprog

from aior import diagnose as dg
from aior.agent import run_agent
from aior.agent.loop import ungrounded
from aior.agent.planning import Planning, Scenario
from aior.agent.sandbox import run_python
from aior.data.kestrelwood import plant_data
from aior.llm import ScriptedClient
from aior.spec import parse_spec
from aior.spec.compile import SpecError, compile_spec

SPEC = parse_spec(Path("ch03/exhibit_draft_b.json").read_text())
pos = st.floats(0.5, 5.0)


@settings(max_examples=25, deadline=None)
@given(pos, pos, pos, pos, pos, pos, st.floats(50, 150),
       st.floats(50, 150))
def test_compiled_spec_matches_linprog(c1, c2, a1, a2, a3, a4, u1, u2):
    data = {"sets": {"P": ["B", "H"], "R": ["m", "a"]},
            "params": {"c": {"B": c1, "H": c2},
                       "a": {("m", "B"): a1, ("m", "H"): a2,
                             ("a", "B"): a3, ("a", "H"): a4},
                       "u": {"m": u1, "a": u2},
                       "d": {"B": 50.0, "H": 30.0}}}
    got = dg.solve(compile_spec(SPEC, data)).objective
    ref = linprog([-c1, -c2], A_ub=[[a1, a2], [a3, a4]], b_ub=[u1, u2],
                  bounds=[(0, 50), (0, 30)], method="highs")
    assert abs(got + ref.fun) < 1e-6 * max(1.0, abs(ref.fun))


def test_compiler_refuses_code_and_nonlinear_terms():
    for expr in ["__import__('os')", "x[p] * x[p] <= d[p]"]:
        spec = SPEC.model_copy(deep=True)
        spec.constraints[1].expression = expr
        with pytest.raises(SpecError):
            compile_spec(spec, {"sets": {"P": ["B"], "R": ["m"]},
                                "params": {"c": {"B": 1.0},
                                           "a": {("m", "B"): 1.0},
                                           "u": {"m": 1.0},
                                           "d": {"B": 1.0}}})


def test_grounding_flags_only_invented_numbers():
    assert ungrounded("net 23,296.44, week 4, and 1,234 USD",
                      [23296.441]) == ["1,234"]


def test_scenario_arguments_are_validated():
    with pytest.raises(ValidationError):
        Scenario.model_validate({"shift_weeks": [5]})


def test_declined_publish_sends_nothing(tmp_path):
    out = tmp_path / "outbox.jsonl"
    tools = Planning(plant_data(), [], out).tools()
    replies = [json.dumps({"action": "call", "tool": "solve_plan",
                           "args": {}}),
               json.dumps({"action": "call", "tool": "publish_plan",
                           "args": {"plan_id": "P1"}}),
               json.dumps({"action": "answer", "answer": "done"})]
    res = run_agent(ScriptedClient(replies), tools, "plan",
                    approve=lambda tool, args: False)
    assert res.answer == "done" and not out.exists()


def test_sandbox_stops_an_endless_loop():
    assert run_python("while True: pass", seconds=1.0).status \
        == "timeout"


# Regression case from the editorial review (December 2026): a shift
# chosen without a price must not be priced as free.
def test_shift_without_a_price_is_rejected():
    import pytest
    from pydantic import ValidationError

    from aior.agent.planning import Scenario
    with pytest.raises(ValidationError):
        Scenario(shift_weeks=[2])
    assert Scenario().cost_per_shift == 0.0
    assert Scenario(shift_weeks=[2], shift_cost=1200).cost_per_shift == 1200
