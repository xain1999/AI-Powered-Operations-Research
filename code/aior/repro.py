"""Reproducibility helpers (Chapter 8): fingerprints of data and an
environment report. A fingerprint changes if and only if the data
change, so it can be stored next to every published number."""
from __future__ import annotations

import dataclasses
import hashlib
import json
import platform
import sys
from importlib import metadata
from typing import Any

PACKAGES = ["numpy", "scipy", "pydantic", "pyomo", "pulp", "highspy",
            "hypothesis", "pytest"]


def _canonical(obj: Any) -> Any:
    """Turn data into JSON-ready values with a fixed order. Every
    scalar is tagged with its type, so 1, 1.0 and "1.0" differ; floats
    are written with repr(), which round-trips exactly."""
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        return {f.name: _canonical(getattr(obj, f.name))
                for f in dataclasses.fields(obj)}
    if isinstance(obj, dict):
        items = [(repr(k), _canonical(v)) for k, v in obj.items()]
        return dict(sorted(items))
    if isinstance(obj, list | tuple):
        return {type(obj).__name__: [_canonical(v) for v in obj]}
    if hasattr(obj, "item") and not isinstance(obj, str):  # NumPy
        return _canonical(obj.item())
    return [type(obj).__name__, repr(obj)]


def fingerprint(obj: Any) -> str:
    """First 16 hex digits (64 bits) of the SHA-256 of the canonical
    form: a change detector. Equal fingerprints mean the data are
    almost certainly unchanged; they are not a proof of equality."""
    text = json.dumps(_canonical(obj), sort_keys=True)
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def env_report() -> dict[str, str]:
    """Interpreter, platform and package versions."""
    out = {"python": platform.python_version(),
           "platform": f"{sys.platform}-{platform.machine()}"}
    for name in PACKAGES:
        try:
            out[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            out[name] = "not installed"
    return out
