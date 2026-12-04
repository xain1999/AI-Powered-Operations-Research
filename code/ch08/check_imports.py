"""Listing 8.12 -- every import in a generated file must be in the
standard library or in the project's lock file. Uses the AST, so
the file is read, never executed."""
import ast
import sys
from pathlib import Path

from packaging.utils import canonicalize_name

LOCK = Path(__file__).parents[1] / "requirements-lock.txt"
ALIASES = {"yaml": "pyyaml", "sklearn": "scikit-learn"}


def imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(), filename=str(path))
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            found.add((node.module or "").split(".")[0])
    return found


locked = {canonicalize_name(line.split("==")[0])
          for line in LOCK.read_text().splitlines()
          if line and not line.startswith("#")}
target = Path(sys.argv[1])
for name in sorted(imports(target)):
    package = canonicalize_name(ALIASES.get(name, name))
    if name in sys.stdlib_module_names:
        verdict = "standard library"
    elif package in locked:
        verdict = "in lock file"
    else:
        verdict = "UNKNOWN -- not in lock file; do not pip install"
    print(f"{name:20} {verdict}")
