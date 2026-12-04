"""Draft, check, and send the findings back until the checks pass
or the round limit is reached. Passing the checks is necessary for
acceptance, not sufficient: the analyst still decides."""
from __future__ import annotations

from pydantic import ValidationError

from ..llm.base import LLMClient, Message
from ..prompts import PromptTemplate
from .checks import Finding, check_spec
from .model import ModelSpec, parse_spec

SCHEMA = ModelSpec.model_json_schema()


def draft_until_clean(client: LLMClient, messages: list[Message],
                      requirements: dict[str, str],
                      repair: PromptTemplate, *, max_rounds: int = 3,
                      **settings) -> tuple[ModelSpec | None,
                                           list[list[Finding]]]:
    msgs, history = list(messages), []
    for _ in range(max_rounds):
        reply = client.chat(msgs, json_schema=SCHEMA, **settings)
        try:
            spec = parse_spec(reply.text)
            findings = check_spec(spec, requirements)
        except ValidationError as err:
            spec = None
            findings = [Finding("error", "schema",
                                f"{err.error_count()} schema errors")]
        history.append(findings)
        if not any(f.level == "error" for f in findings):
            return spec, history
        report = "\n".join(f"- [{f.check}] {f.message}"
                           for f in findings)
        msgs.append(Message("assistant", reply.text))
        msgs += repair.render(findings=report)
    return None, history
