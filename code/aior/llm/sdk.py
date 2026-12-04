"""Adapters for paid APIs [PAID API]. Each SDK is imported only when
its adapter is created, so readers without keys never need it.
Parameter names differ between providers and change over time;
keeping them here means a change touches one file, not the book."""
from __future__ import annotations

import json
from typing import Any

from .base import ChatResult, Message


class OpenAIClient:
    """pip install openai; reads OPENAI_API_KEY."""
    provider = "openai"

    def __init__(self, model: str, client: Any = None) -> None:
        if client is None:
            from openai import OpenAI
            client = OpenAI()
        self.model, self._client = model, client

    def chat(self, messages: list[Message], *,
             temperature: float = 0.0, max_tokens: int = 2048,
             seed: int | None = None,
             json_schema: dict | None = None) -> ChatResult:
        kwargs: dict = {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content}
                         for m in messages],
            "temperature": temperature,
            "max_completion_tokens": max_tokens,
        }
        if seed is not None:
            kwargs["seed"] = seed
        if json_schema is not None:
            kwargs["response_format"] = {
                "type": "json_schema",
                "json_schema": {"name": "output",
                                "schema": json_schema}}
        r = self._client.chat.completions.create(**kwargs)
        usage = getattr(r, "usage", None)
        return ChatResult(
            text=r.choices[0].message.content or "",
            model=r.model, provider=self.provider,
            input_tokens=getattr(usage, "prompt_tokens", None),
            output_tokens=getattr(usage, "completion_tokens", None))


class AnthropicClient:
    """pip install anthropic; reads ANTHROPIC_API_KEY.
    The Messages API takes no seed, so `seed` is ignored."""
    provider = "anthropic"

    def __init__(self, model: str, client: Any = None) -> None:
        if client is None:
            from anthropic import Anthropic
            client = Anthropic()
        self.model, self._client = model, client

    def chat(self, messages: list[Message], *,
             temperature: float = 0.0, max_tokens: int = 2048,
             seed: int | None = None,
             json_schema: dict | None = None) -> ChatResult:
        sys_text = "\n\n".join(m.content for m in messages
                               if m.role == "system")
        if json_schema is not None:   # portable: validate later
            sys_text += ("\n\nReply with JSON only, matching this "
                         "schema:\n" + json.dumps(json_schema))
        kwargs: dict = {
            "model": self.model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": [{"role": m.role, "content": m.content}
                         for m in messages if m.role != "system"],
        }
        if sys_text.strip():
            kwargs["system"] = sys_text.strip()
        r = self._client.messages.create(**kwargs)
        text = "".join(b.text for b in r.content if b.type == "text")
        return ChatResult(
            text=text, model=r.model, provider=self.provider,
            input_tokens=r.usage.input_tokens,
            output_tokens=r.usage.output_tokens)
