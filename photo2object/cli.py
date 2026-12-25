"""Command line: `photo2object build | doctor`."""

from __future__ import annotations

import argparse
import sys

from . import __version__, doctor


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="photo2object", description="A photo of an object to a real-size 3D model.")
    p.add_argument("--version", action="version", version=f"photo2object {__version__}")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("build", help="photo to 3D model (not ready yet)")
    sub.add_parser("doctor", help="check that this machine can build objects")
    return p


def main(argv: list[str] | None = None) -> int:
    command = build_parser().parse_args(argv).command
    if command == "doctor":
        return doctor.report(doctor.run_checks())
    print(f"photo2object {command}: not implemented yet in {__version__}.", file=sys.stderr)
    return 2
