"""Local open-weight models served by Ollama: free, and no data
leaves the machine. Uses only the standard library."""
from __future__ import annotations

import json
import urllib.request

from .base import ChatResult, Message


class OllamaClient:
    provider = "ollama"

    def __init__(self, model: str,
                 host: str = "http://localhost:11434",
                 timeout: float = 300.0) -> None:
        self.model = model
        self.host = host.rstrip("/")
        self.timeout = timeout

    def chat(self, messages: list[Message], *,
             temperature: float = 0.0, max_tokens: int = 2048,
             seed: int | None = None,
             json_schema: dict | None = None) -> ChatResult:
        options: dict = {"temperature": temperature,
                         "num_predict": max_tokens}
        if seed is not None:
            options["seed"] = seed
        body: dict = {
            "model": self.model,
            "stream": False,
            "options": options,
            "messages": [{"role": m.role, "content": m.content}
                         for m in messages],
        }
        if json_schema is not None:
            body["format"] = json_schema    # output must match schema
        request = urllib.request.Request(
            f"{self.host}/api/chat",
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(request,
                                    timeout=self.timeout) as resp:
            data = json.load(resp)
        return ChatResult(
            text=data["message"]["content"],
            model=data.get("model", self.model),
            provider=self.provider,
            input_tokens=data.get("prompt_eval_count"),
            output_tokens=data.get("eval_count"),
            raw=data)
