"""The agent loop. The model proposes one step at a time as JSON;
code validates it, asks for approval where required, runs the tool,
and returns the result as data. Final answers are checked so that
every number in them comes from a tool result."""
from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ValidationError

from ..llm.base import LLMClient, Message, user
from ..prompts import PromptTemplate
from .tools import Tool, ToolError, describe

PROMPT = PromptTemplate.load(Path(__file__).parents[2] / "prompts"
                             / "agent.v1.txt")
NUMBER = re.compile(r"(?<![\w.])-?\d[\d,]*(?:\.\d+)?")


class Step(BaseModel):
    action: Literal["call", "answer"]
    tool: str | None = None
    args: dict = {}
    answer: str | None = None


@dataclass
class AgentResult:
    answer: str | None
    events: list[dict] = field(default_factory=list)

    def count(self, kind: str) -> int:
        return sum(e["kind"] == kind for e in self.events)


def numbers_in(obj) -> list[float]:
    """Every number in a tool result, recursively."""
    if isinstance(obj, bool):
        return []
    if isinstance(obj, int | float):
        return [float(obj)]
    if isinstance(obj, dict):
        return [x for v in obj.values() for x in numbers_in(v)]
    if isinstance(obj, list):
        return [x for v in obj for x in numbers_in(v)]
    return []


def ungrounded(text: str, known: list[float]) -> list[str]:
    """Numbers in `text` that match no known number at the precision
    they are written with. Small integers (counts, weeks) pass."""
    bad = []
    for tok in NUMBER.findall(text):
        val = float(tok.replace(",", ""))
        if val.is_integer() and abs(val) <= 10:
            continue
        dec = len(tok.split(".")[1]) if "." in tok else 0
        tol = 0.5 * 10 ** -dec + 1e-9
        if not any(abs(val - k) <= tol or abs(val + k) <= tol
                   for k in known):
            bad.append(tok)
    return bad


def run_agent(client: LLMClient, tools: list[Tool], task: str, *,
              approve: Callable[[str, dict], bool],
              max_steps: int = 10,
              log_path: str | Path | None = None) -> AgentResult:
    by_name = {t.name: t for t in tools}
    messages = PROMPT.render(tools=describe(tools), task=task)
    known = numbers_in([float(x.replace(",", ""))
                        for x in NUMBER.findall(task)])
    result = AgentResult(None)
    now = {"step": 0}
    schema = Step.model_json_schema()

    def event(kind: str, **detail) -> None:
        result.events.append({"step": now["step"], "kind": kind,
                              **detail})

    def feedback(text: str) -> None:
        messages.append(user(f"<error>{text}</error>"))

    for n in range(1, max_steps + 1):
        now["step"] = n
        reply = client.chat(messages, json_schema=schema)
        messages.append(Message("assistant", reply.text))
        try:
            s = Step.model_validate_json(reply.text)
        except ValidationError as e:
            event("invalid_reply", error=_short(e))
            feedback(f"Reply is not a valid step: {_short(e)}")
            continue
        if s.action == "answer":
            bad = ungrounded(s.answer or "", known)
            if bad:
                event("ungrounded", numbers=bad, answer=s.answer)
                feedback("These numbers appear in no tool result: "
                         + ", ".join(bad) + ". Use a tool or remove "
                         "them.")
                continue
            event("answer", answer=s.answer)
            result.answer = s.answer
            break
        tool = by_name.get(s.tool or "")
        if tool is None:
            event("unknown_tool", tool=s.tool)
            feedback(f"There is no tool '{s.tool}'.")
            continue
        try:
            args = tool.args.model_validate(s.args)
        except ValidationError as e:
            event("invalid_args", tool=tool.name, error=_short(e))
            feedback(f"Arguments for {tool.name} are invalid: "
                     f"{_short(e)}")
            continue
        if tool.needs_approval:
            ok = approve(tool.name, args.model_dump())
            event("approval", tool=tool.name, granted=ok,
                  args=args.model_dump(exclude_defaults=True))
            if not ok:
                feedback(f"A person declined the call to {tool.name}.")
                continue
        try:
            out = tool.run(args)
        except ToolError as e:
            event("tool_error", tool=tool.name, error=str(e))
            feedback(f"{tool.name} failed: {e}")
            continue
        known += numbers_in(out)
        event("tool", tool=tool.name,
              args=args.model_dump(exclude_defaults=True), result=out)
        data = json.dumps(out).replace("<", "\\u003c")  # no tags
        messages.append(user(f'<tool_result name="{tool.name}">\n'
                             f"{data}\n</tool_result>"))
    else:
        event("stopped", reason=f"no answer after {max_steps} steps")
    if log_path is not None:
        with Path(log_path).open("w", encoding="utf-8") as fh:
            for ev in result.events:
                fh.write(json.dumps(ev) + "\n")
    return result


def _short(e: ValidationError) -> str:
    return "; ".join(f"{'.'.join(map(str, d['loc'])) or 'reply'}: "
                     f"{d['msg']}" for d in e.errors())
