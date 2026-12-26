"""Scripts that run inside Blender, and a helper to run them."""

from __future__ import annotations

import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent


class BlenderError(RuntimeError):
    pass


def run(script: str, *args: object, timeout: float = 1200) -> str:
    from ..doctor import find_blender

    exe = find_blender()
    if not exe:
        raise BlenderError("Blender not found: install Blender 4.2 or newer, or set BLENDER to its path")
    cmd = [exe, "-b", "--factory-startup", "-P", str(HERE / script), "--", *map(str, args)]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired as error:
        raise BlenderError(f"{script} took longer than {timeout:.0f} s") from error
    if p.returncode or "Traceback" in p.stdout + p.stderr:
        raise BlenderError(f"{script} failed:\n" + "\n".join((p.stdout + p.stderr).strip().splitlines()[-12:]))
    return p.stdout
