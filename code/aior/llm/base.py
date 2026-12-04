"""The one interface every model adapter implements."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, Protocol

Role = Literal["system", "user", "assistant"]


@dataclass(frozen=True)
class Message:
    role: Role
    content: str


def system(text: str) -> Message:
    return Message("system", text)


def user(text: str) -> Message:
    return Message("user", text)


@dataclass(frozen=True)
class ChatResult:
    text: str                       # the model's reply
    model: str                      # model name reported by provider
    provider: str                   # "ollama", "openai", ...
    input_tokens: int | None = None
    output_tokens: int | None = None
    raw: dict = field(default_factory=dict, repr=False)


class LLMClient(Protocol):
    """Anything with this method can be used throughout the book."""

    provider: str
    model: str

    def chat(self, messages: list[Message], *,
             temperature: float = 0.0, max_tokens: int = 2048,
             seed: int | None = None,
             json_schema: dict | None = None) -> ChatResult:
        ...
