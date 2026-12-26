"""`photo2object doctor`: check that this machine can build objects, and say what to fix."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from importlib.util import find_spec
from pathlib import Path

OK, WARN, FAIL = "ok", "warn", "fail"
MIN_BLENDER = (4, 2)
MIN_VRAM_MIB = 7_500  # cards sold as 8 GB report a little less than 8192
MIN_DISK_GB = 15


@dataclass(frozen=True)
class Check:
    name: str
    status: str
    detail: str
    hint: str = ""


def run(cmd: list[str], timeout: float = 30) -> str | None:
    """stdout of a command, or None if it is missing, fails or hangs."""
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return p.stdout if p.returncode == 0 else None


def find_blender() -> str | None:
    """The BLENDER variable, or `blender` on PATH."""
    return os.environ.get("BLENDER") or shutil.which("blender")


def check_blender(version_text: str | None) -> Check:
    m = re.search(r"Blender (\d+)\.(\d+)", version_text or "")
    if not m:
        return Check("Blender", FAIL, "not found", "install Blender 4.2 or newer, on PATH or with BLENDER set")
    version = int(m[1]), int(m[2])
    if version < MIN_BLENDER:
        return Check("Blender", FAIL, m[0], "Blender 4.2 or newer is needed")
    return Check("Blender", OK, m[0])


def check_gpu(memory_mib: str | None) -> Check:
    """`memory_mib`: one total per line, as nvidia-smi prints them."""
    totals = [int(x) for x in (memory_mib or "").split() if x.isdigit()]
    if not totals:
        return Check("GPU", FAIL, "no NVIDIA GPU found", "generating a shape locally needs one with 8 GB")
    status = OK if max(totals) >= MIN_VRAM_MIB else WARN
    return Check("GPU", status, f"{max(totals) / 1024:.0f} GB", "" if status == OK else "8 GB is recommended")


def check_shape_parts(found: bool) -> Check:
    return Check("Shape model", OK if found else FAIL, "installed" if found else "not installed",
                 "" if found else "uv sync --extra triposg")


def check_disk(free_gb: float) -> Check:
    low = free_gb < MIN_DISK_GB
    return Check("Disk", WARN if low else OK, f"{free_gb:.0f} GB free", f"keep {MIN_DISK_GB} GB free" if low else "")


def free_disk_gb() -> float:
    """Free space at home. Under WSL the virtual disk reports more than C: can really hold."""
    free = [shutil.disk_usage(Path.home()).free]
    if "WSL_DISTRO_NAME" in os.environ and Path("/mnt/c").is_dir():
        free.append(shutil.disk_usage("/mnt/c").free)
    return min(free) / 1e9


def run_checks() -> list[Check]:
    return [
        check_blender(run([find_blender() or "blender", "--version"])),
        check_gpu(run(["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"])),
        check_shape_parts(all(find_spec(name) for name in ("torch", "skimage"))),
        check_disk(free_disk_gb()),
    ]


def report(checks: list[Check]) -> int:
    for c in checks:
        print(f"[{c.status}] {c.name}: {c.detail}" + (f"\n       fix: {c.hint}" if c.hint else ""))
    return int(any(c.status == FAIL for c in checks))
