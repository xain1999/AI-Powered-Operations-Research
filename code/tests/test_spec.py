"""Tests for model specifications, checks, templates and the
draft-check-repair loop (Chapter 3). Offline and deterministic."""
import json
import sys
from pathlib import Path

import pytest

from aior.llm import ScriptedClient
from aior.prompts import PromptTemplate
from aior.spec import ModelSpec, check_spec, draft_until_clean, rubric
from aior.spec.model import parse_spec

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ch03"))
from requirements import REQUIREMENTS  # noqa: E402

DRAFT_A = (ROOT / "ch03" / "exhibit_draft_a.json").read_text()
DRAFT_B = (ROOT / "ch03" / "exhibit_draft_b.json").read_text()
REPAIR = PromptTemplate.load(ROOT / "prompts" / "repair.v1.txt")


def checks_failed(text):
    findings = check_spec(parse_spec(text), REQUIREMENTS)
    return {c for c, v in rubric(findings).items() if v == "FAIL"}


def test_draft_a_fails_exactly_index_order_and_coverage():
    assert checks_failed(DRAFT_A) == {"index order",
                                      "requirement coverage"}


def test_draft_b_passes_every_check():
    assert checks_failed(DRAFT_B) == set()


def test_parse_accepts_fenced_json():
    assert parse_spec("```json\n" + DRAFT_B + "\n```").name


def _mutate(edit):
    data = json.loads(DRAFT_B)
    edit(data)
    return json.dumps(data)


def test_unbound_index_is_found():
    def edit(d):
        d["constraints"][1]["for_all"] = []
    assert "free indices" in checks_failed(_mutate(edit))


def test_undeclared_symbol_is_found():
    def edit(d):
        d["constraints"][1]["expression"] = "x[p] <= dmax[p]"
    assert "declared symbols" in checks_failed(_mutate(edit))


def test_wrong_arity_is_found():
    def edit(d):
        d["constraints"][0]["expression"] = "sum(p in P: a[p]) <= u[r]"
    assert "index arity" in checks_failed(_mutate(edit))


def test_unknown_requirement_is_found():
    def edit(d):
        d["constraints"][1]["requirements"] = ["R4", "R5", "R9"]
    assert "sourced constraints" in checks_failed(_mutate(edit))


def test_template_requires_exactly_its_fields():
    t = PromptTemplate("t", "1", "Role: $role", "Do $task.")
    assert t.fields == {"role", "task"}
    with pytest.raises(KeyError):
        t.render(role="analyst")
    with pytest.raises(KeyError):
        t.render(role="a", task="b", extra="c")
    msgs = t.render(role="analyst", task="it")
    assert [m.content for m in msgs] == ["Role: analyst", "Do it."]


def test_fingerprint_changes_with_text():
    a = PromptTemplate("t", "1", "s", "u")
    b = PromptTemplate("t", "1", "s", "u!")
    assert a.fingerprint != b.fingerprint


def test_loop_repairs_once_and_sends_findings_back():
    client = ScriptedClient([DRAFT_A, DRAFT_B])
    spec, history = draft_until_clean(client, [], REQUIREMENTS,
                                      REPAIR)
    assert isinstance(spec, ModelSpec) and len(history) == 2
    feedback = client.calls[1][-1].content
    assert "R5 is not covered" in feedback and "a[p,r]" in feedback


def test_loop_gives_up_after_max_rounds():
    client = ScriptedClient([DRAFT_A] * 3)
    spec, history = draft_until_clean(client, [], REQUIREMENTS,
                                      REPAIR, max_rounds=3)
    assert spec is None and len(history) == 3


def test_schema_violation_is_reported_not_raised():
    bad = DRAFT_B.replace('"nonnegative"', '"positive-ish"')
    client = ScriptedClient([bad, DRAFT_B])
    spec, history = draft_until_clean(client, [], REQUIREMENTS,
                                      REPAIR)
    assert history[0][0].check == "schema" and spec is not None


# Regression cases from the editorial review (December 2026): a free
# index after a sum, a binder over the wrong set, nested and adjacent
# scopes, schema errors in the rubric, and uncited constraints.
def _objective(expr):
    def edit(d):
        d["objective"]["expression"] = expr
    return checks_failed(_mutate(edit))


def test_index_used_after_its_sum_is_free():
    assert "free indices" in _objective("sum(p in P: c[p] * x[p]) + x[p]")


def test_binder_over_the_wrong_set_is_found():
    assert "index order" in _objective("sum(p in R: c[p] * x[p])")


def test_nested_and_adjacent_scopes_are_accepted():
    assert _objective("sum(p in P: c[p] * x[p]) + "
                      "sum(p in P: sum(r in R: a[r,p] * x[p]))") == set()


def test_schema_error_fails_schema_and_evaluates_nothing():
    from aior.spec.checks import Finding
    r = rubric([Finding("error", "schema", "not valid JSON")])
    assert r["schema"] == "FAIL"
    assert all(v == "NOT RUN" for k, v in r.items() if k != "schema")


def test_constraint_without_a_requirement_fails():
    def edit(d):
        d["constraints"][1]["requirements"] = []
        d["objective"]["requirements"] += ["R4", "R5"]
    assert "sourced constraints" in checks_failed(_mutate(edit))



# Found when the outputs were regenerated (December 2026): an index
# argument such as t-1 is one argument, not three.
def test_shifted_index_is_one_argument():
    sys.path.insert(0, str(ROOT / "ch04"))
    from requirements4 import REQUIREMENTS as REQ4
    spec = parse_spec((ROOT / "ch04" / "plan_spec.json").read_text())
    assert check_spec(spec, REQ4) == []
