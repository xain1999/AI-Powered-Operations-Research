"""Appendices: tables generated from the chapters and the repository,
so that the reference matter cannot drift from the book."""
import ast
import platform
import re
from pathlib import Path

BOOK = Path("..")
CH = sorted(BOOK.glob("chapters/ch*.tex"))
OUT = Path("appendix")
if not CH:
    raise SystemExit("appendix tables are built from the book's LaTeX "
                     "sources, which this repository does not include")


def chapter(f: Path) -> int:
    m = re.search(r"ch(\d+)", f.name)
    assert m
    return int(m.group(1))


def flat(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


# A: every model box, in order
rows = []
for f in CH:
    t = f.read_text()
    for m in re.finditer(r"\\begin\{modelbox\}\[label=([\w:-]+)\]"
                         r"\{((?:[^{}]|\{[^{}]*\})*)\}", t):
        rows.append((chapter(f), flat(m.group(2)), m.group(1)))
with open(OUT / "tab_models.tex", "w") as fh:
    for ch, title, label in rows:
        fh.write(f"{ch} & {title} & \\cref{{{label}}}\\\\\n")
print(f"model boxes: {len(rows)}")

# D: every prompt template, where it is shown and where it is used
prompts = sorted((BOOK / "code" / "prompts").glob("*.txt"))
shown = {}
for f in CH:
    text = f.read_text()
    for m in re.finditer(r"\\promptfile\[label=([\w:-]+)\]"
                         r"\{(?:[^{}]|\{[^{}]*\})*\}\s*"
                         r"\{%?\s*code/prompts/([\w.]+)\.txt\}", text):
        shown.setdefault(m.group(2), (chapter(f), m.group(1)))
with open(OUT / "tab_prompts.tex", "w") as fh:
    for p in prompts:
        head = dict(re.findall(r"^(id|version):\s*(\S+)", p.read_text(),
                               re.M))
        stem = p.stem
        esc = stem.replace("_", r"\_")
        used = sorted({chapter(f) for f in CH
                       if stem in f.read_text()
                       or esc in f.read_text()})
        where = (f"\\cref{{{shown[stem][1]}}}" if stem in shown
                 else "not shown")
        fh.write(f"\\texttt{{{head['id']}}} & {head['version']} & "
                 f"{where} & {', '.join(map(str, used))}\\\\\n")
print(f"prompts: {len(prompts)}, shown in a chapter: {len(shown)}")

# E: the package, one line per module from its docstring
lines = []
for f in sorted((BOOK / "code" / "aior").rglob("*.py")):
    rel = f.relative_to(BOOK / "code").as_posix()
    doc = ast.get_docstring(ast.parse(f.read_text())) or ""
    first = flat(doc.split("\n\n")[0])
    first = re.sub(r"^Chapters? [\d, and-]+: ", "", first)
    first = re.split(r"(?<=[a-z0-9)])\. ", first)[0]
    first = first.replace('"', "")
    first = first[:1].upper() + first[1:]
    if f.name == "__init__.py" and not first:
        continue
    lines.append((rel, first.rstrip(".")))
with open(OUT / "tab_modules.tex", "w") as fh:
    for rel, doc in lines:
        doc = doc.replace("_", r"\_").replace("%", r"\%")
        doc = doc.replace("&", r"\&").replace("#", r"\#")
        fh.write(f"\\path{{{rel}}} & {doc}\\\\\n")
print(f"modules: {len(lines)}")

# B: the pinned versions of the main dependencies
lock = dict(re.findall(r"^([\w.-]+)==(\S+)",
                       (BOOK / "code" / "requirements-lock.txt")
                       .read_text(), re.M))
main = ["numpy", "scipy", "pandas", "pyomo", "pulp", "highspy",
        "ortools", "networkx", "scikit-learn", "pydantic",
        "pytest", "hypothesis", "ruff", "mypy"]
# optional extras, pinned in pyproject.toml rather than in the lock
toml = (BOOK / "code" / "pyproject.toml").read_text()
extras = dict(re.findall(r'"([\w.-]+)==([^"]+)"', toml))
with open(OUT / "tab_versions.tex", "w") as fh:
    fh.write(f"Python & {platform.python_version()} (this edition's "
             "build)\\\\\n")
    for p in main:
        fh.write(f"{p} & {lock[p]}\\\\\n")
    for p, v in sorted(extras.items()):
        fh.write(f"{p} & {v} (optional extra)\\\\\n")
print("pinned:", ", ".join(f"{p} {lock.get(p, '-')}" for p in main))

# Glossary: each term with the chapter of its principal definition:
# the chapter in PRINCIPAL if given, otherwise the
# first chapter that defines it (the term inside \emph{} or \index{}),
# otherwise the first chapter that uses it.
texts = [(chapter(f), f.read_text()) for f in CH]
missing = []
PRINCIPAL = {"Faulty Draft": 1, "Independent checker": 5}


def defining(pattern: str, t: str) -> bool:
    return any(re.search(pattern, m, re.I) for m in re.findall(
        r"\\(?:emph|index)\{([^{}]*)\}", t))


with open(OUT / "glossary.tex", "w") as fh:
    for line in sorted((OUT / "glossary.csv").read_text()
                       .splitlines()[1:], key=str.lower):
        term, definition, pattern = line.split("|", 2)
        first = PRINCIPAL.get(term) or next(
            (ch for ch, t in texts if defining(pattern, t)),
            next((ch for ch, t in texts
                  if re.search(pattern, t, re.I)), None))
        if first is None:
            missing.append(term)
            where = ""
        else:
            where = f" (Chapter~{first})"
        fh.write(f"\\item[{term}] {definition}{where}\n")
print(f"glossary terms not found in any chapter: {missing}")
