"""Chapter 22: where every artifact of the project came from. Files an
assistant drafted must carry the marker or be listed in the manifest;
third-party data must name its source and license."""
from __future__ import annotations

import csv
import fnmatch
from pathlib import Path

MARK = "[AI exhibit - constructed]"
LOOKS_AI = ("exhibit*", "*_ai.*", "faulty_*", "draft_*",
            "transcripts/*.json", "*_replies.json")
SKIP = ("*.out", "*.pyc", "*.tex")


def manifest(root: Path) -> dict[str, dict]:
    with open(root / "provenance.csv", newline="") as fh:
        return {r["path"]: r for r in csv.DictReader(fh)}


def looks_ai(rel: str) -> bool:
    return any(fnmatch.fnmatch(rel, f"*{p}") for p in LOOKS_AI)


def scan(root: Path) -> dict[str, list[str]]:
    """Every file that looks AI-drafted or carries the marker, sorted
    into: marked, listed (in the manifest), and unaccounted."""
    listed = manifest(root)
    out: dict[str, list[str]] = {"marked": [], "listed": [],
                                 "unaccounted": []}
    for f in sorted(root.rglob("*")):
        rel = f.relative_to(root).as_posix()
        if not f.is_file() or any(fnmatch.fnmatch(rel, s)
                                  for s in SKIP):
            continue
        try:
            text = f.read_text()
        except UnicodeDecodeError:
            continue
        if rel == "aior/risk/provenance.py":   # defines the marker
            continue
        if MARK in text:
            out["marked"].append(rel)
        elif listed.get(rel, {}).get("origin") == "ai-constructed":
            out["listed"].append(rel)
        elif looks_ai(rel):
            out["unaccounted"].append(rel)
    return out


def third_party(root: Path) -> list[str]:
    """Problems with the manifest's third-party entries."""
    bad = []
    for rel, r in manifest(root).items():
        if not (root / rel).exists():
            bad.append(f"{rel}: listed but missing")
        if r["origin"] == "third-party" and not (r["license"]
                                                 and r["source"]):
            bad.append(f"{rel}: no license or source")
    return bad
