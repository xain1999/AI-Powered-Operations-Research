"""Record every model call so that an AI exhibit can be traced to
the exact prompt, model, settings and time that produced it."""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from .base import ChatResult, LLMClient, Message


def prompt_hash(messages: list[Message]) -> str:
    """Stable fingerprint of a prompt (same text -> same hash)."""
    payload = json.dumps([asdict(m) for m in messages],
                         ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def logged_chat(client: LLMClient, messages: list[Message],
                log_path: str | Path, *, meta: dict | None = None,
                **settings) -> ChatResult:
    """Call the model and append one JSON line to `log_path`.
    `meta` records context such as the prompt template version."""
    result = client.chat(messages, **settings)
    record = {
        "utc": datetime.now(UTC).isoformat(
            timespec="seconds"),
        "provider": result.provider,
        "model": result.model,
        "settings": settings,
        "meta": meta or {},
        "prompt_sha256_16": prompt_hash(messages),
        "messages": [asdict(m) for m in messages],
        "reply": result.text,
        "tokens": [result.input_tokens, result.output_tokens],
    }
    path = Path(log_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    return result
