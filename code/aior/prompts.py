"""Versioned prompt templates stored as text files, so the prompt
printed in the book is the prompt the code sends.

File format:
    id: formulate-lp
    version: 1.0
    --- system ---
    ...text with $placeholders...
    --- user ---
    ...text with $placeholders...
"""
from __future__ import annotations

import hashlib
import string
from dataclasses import dataclass
from pathlib import Path

from .llm.base import Message


@dataclass(frozen=True)
class PromptTemplate:
    id: str
    version: str
    system: str
    user: str

    @classmethod
    def load(cls, path: str | Path) -> PromptTemplate:
        text = Path(path).read_text(encoding="utf-8")
        head, rest = text.split("--- system ---\n", 1)
        sys_text, user_text = rest.split("--- user ---\n", 1)
        meta = dict(line.split(":", 1) for line in head.splitlines()
                    if ":" in line)
        return cls(meta["id"].strip(), meta["version"].strip(),
                   sys_text.strip(), user_text.strip())

    @property
    def fields(self) -> set[str]:
        found = set()
        for part in (self.system, self.user):
            for _, named, braced, _ in string.Template.pattern.findall(
                    part):
                found.add(named or braced)
        return found - {""}

    @property
    def fingerprint(self) -> str:
        raw = f"{self.system}\n---\n{self.user}".encode()
        return hashlib.sha256(raw).hexdigest()[:12]

    def render(self, **values: str) -> list[Message]:
        missing = self.fields - set(values)
        extra = set(values) - self.fields
        if missing or extra:
            raise KeyError(f"missing {sorted(missing)}, "
                           f"unexpected {sorted(extra)}")
        fill = string.Template
        out = [Message("user", fill(self.user).substitute(values))]
        if self.system:
            out.insert(0, Message("system",
                                  fill(self.system).substitute(values)))
        return out

    def meta(self) -> dict[str, str]:
        """What to record in the call log."""
        return {"template": self.id, "version": self.version,
                "fingerprint": self.fingerprint}
