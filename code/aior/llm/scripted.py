"""A stand-in model that returns prepared replies. Used in tests,
in offline runs, and to replay recorded responses exactly."""
from __future__ import annotations

from .base import ChatResult, Message


class ScriptedClient:
    provider = "scripted"

    def __init__(self, replies: list[str],
                 model: str = "scripted") -> None:
        self.model = model
        self._replies = list(replies)
        self.calls: list[list[Message]] = []   # what was asked

    def chat(self, messages: list[Message], *,
             temperature: float = 0.0, max_tokens: int = 2048,
             seed: int | None = None,
             json_schema: dict | None = None) -> ChatResult:
        if not self._replies:
            raise RuntimeError("ScriptedClient has no replies left")
        self.calls.append(list(messages))
        return ChatResult(text=self._replies.pop(0),
                          model=self.model, provider=self.provider)
