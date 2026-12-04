"""Chapter 16: what the subprocess sandbox contains, and what it
does not."""
from aior.agent.sandbox import run_python

CASES = {
    "ordinary code": "print(sum(range(10)))",
    "endless loop": "while True:\n    pass",
    "memory bomb": "x = bytearray(4 * 1024**3)",
    "environment": "import os; print(dict(os.environ))",
    "reads a system file": "print(open('/etc/passwd').read()[:20])",
}
for name, code in CASES.items():
    r = run_python(code, seconds=2.0, memory_mb=512)
    detail = (r.stdout.strip() or r.stderr.splitlines()[-1]
              if (r.stdout.strip() or r.stderr) else "")
    print(f"{name:20s} {r.status:8s} {detail[:44]}")
