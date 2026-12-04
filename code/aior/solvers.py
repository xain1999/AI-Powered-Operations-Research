"""Locate solver executables installed outside Python. Ipopt and
Couenne come from `pip install idaes-pse && idaes get-extensions`,
which places them in ~/.idaes/bin (Appendix B)."""
import os
from pathlib import Path


def use_idaes_binaries() -> None:
    folder = Path.home() / ".idaes" / "bin"
    if folder.is_dir() and str(folder) not in os.environ["PATH"]:
        os.environ["PATH"] = f"{folder}{os.pathsep}{os.environ['PATH']}"
