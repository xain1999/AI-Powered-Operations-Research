"""Tools an agent may call. Each has a pydantic model for its
arguments, so a call is validated before anything runs."""
from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass

from pydantic import BaseModel


class ToolError(RuntimeError):
    """A tool refused or failed; the message goes back to the model."""


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    args: type[BaseModel]
    run: Callable[[BaseModel], dict]
    needs_approval: bool = False     # a person must approve each call

    def spec(self) -> dict:
        return {"name": self.name, "description": self.description,
                "needs_approval": self.needs_approval,
                "arguments": self.args.model_json_schema()}


def describe(tools: list[Tool]) -> str:
    return json.dumps([t.spec() for t in tools], indent=1)
