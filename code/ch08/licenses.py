"""Section 8.8 -- the declared license of every pinned package, read
from the installed metadata. A declaration is a starting point for a
review, not a legal opinion."""
import textwrap
from importlib import metadata
from pathlib import Path

LOCK = Path(__file__).parents[1] / "requirements-lock.txt"


def declared(name: str) -> str:
    md = metadata.metadata(name)
    if md.get("License-Expression"):
        return md["License-Expression"]
    lic = (md.get("License") or "").strip()
    if lic and len(lic) < 40 and "\n" not in lic:
        return lic
    classifiers = [c.split(" :: ")[-1] for c in
                   md.get_all("Classifier") or []
                   if c.startswith("License ::")]
    return "; ".join(classifiers) or "not declared"


groups: dict[str, list[str]] = {}
for line in LOCK.read_text().splitlines():
    if line and not line.startswith("#"):
        name = line.split("==")[0]
        groups.setdefault(declared(name), []).append(name)
for lic, names in sorted(groups.items(), key=lambda g: -len(g[1])):
    print(textwrap.fill(f"{lic}: {', '.join(names)}", 70,
                        subsequent_indent="    "))
