"""Run untrusted Python in a separate process with a time limit, a
memory limit, no inherited environment and an empty working folder.
This contains mistakes such as endless loops; it is not a security
boundary. Code from untrusted sources belongs in a container or a
virtual machine without network access."""
from __future__ import annotations

import resource
import subprocess
import sys
import tempfile
from dataclasses import dataclass


@dataclass(frozen=True)
class RunResult:
    status: str        # "ok", "error" or "timeout"
    stdout: str
    stderr: str


def run_python(code: str, *, seconds: float = 5.0,
               memory_mb: int = 512) -> RunResult:
    def limits() -> None:                  # runs in the child
        mem = memory_mb * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (mem, mem))
        resource.setrlimit(resource.RLIMIT_FSIZE, (1 << 20, 1 << 20))

    with tempfile.TemporaryDirectory() as cwd:
        try:
            p = subprocess.run([sys.executable, "-I", "-c", code],
                               cwd=cwd, env={}, capture_output=True,
                               text=True, timeout=seconds,
                               preexec_fn=limits)
        except subprocess.TimeoutExpired:
            return RunResult("timeout", "", f"killed after {seconds} s")
    status = "ok" if p.returncode == 0 else "error"
    return RunResult(status, p.stdout, p.stderr.strip()[-300:])
