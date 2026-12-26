"""Command line: `photo2object build | doctor`."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__, doctor
from .size import KNOWN, Source, parse_evidence, parse_reference


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="photo2object", description="A photo of an object to a real-size 3D model.")
    p.add_argument("--version", action="version", version=f"photo2object {__version__}")
    sub = p.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build", help="photo to 3D model", description="At least one size is needed; several check each "
                       "other. A size is an axis and a length: height=75cm, or a range: width=40cm..50cm.")
    b.add_argument("photo", type=Path)
    b.add_argument("-o", "--out", type=Path, help="folder for the results (default: out/<photo>)")
    b.add_argument("--name", help="the object's name in Blender (default: the photo's)")
    b.add_argument("--measured", action="append", default=[], metavar="AXIS=LENGTH", help="you measured it")
    b.add_argument("--product", action="append", default=[], metavar="AXIS=LENGTH", help="from the product's page")
    b.add_argument("--typical", action="append", default=[], metavar="AXIS=RANGE",
                   help="what such things usually measure")
    b.add_argument("--reference", metavar="THING=X0,Y0,X1,Y1",
                   help="something of known size on the same surface ('upright ...' if it stands): "
                        f"{', '.join(KNOWN)} or a length, and the two ends of its longest side in the photo's pixels")
    b.add_argument("--box", metavar="X0,Y0,X1,Y1", help="which object, when several stand out")
    b.add_argument("--seed", type=int, default=42, help="another number gives another try at the shape")
    b.add_argument("--shape", type=Path, metavar="RAW.GLB", help="reuse the shape of an earlier run")
    b.add_argument("--json", action="store_true", help="print the whole report")
    sub.add_parser("doctor", help="check that this machine can build objects")
    return p


def build_command(args: argparse.Namespace) -> int:
    evidence = [parse_evidence(text, source) for source, texts in
                ((Source.MEASURED, args.measured), (Source.PRODUCT, args.product), (Source.TYPICAL, args.typical))
                for text in texts]
    box = None
    if args.box:
        box = tuple(int(v) for v in args.box.split(","))
        if len(box) != 4 or box[0] >= box[2] or box[1] >= box[3]:
            raise ValueError("--box is left,top,right,bottom in pixels")
    from .build import build

    report = build(args.photo, args.out or Path("out") / args.photo.stem, evidence,
                   parse_reference(args.reference) if args.reference else None, box, args.name, args.seed, args.shape,
                   say=lambda text: print(f"photo2object: {text}", file=sys.stderr, flush=True))
    if args.json:
        print(json.dumps(report, indent=1, ensure_ascii=False))
        return 0
    m = report["metres"]
    print(f"{report['glb']}\n{m['width'] * 100:.1f} x {m['height'] * 100:.1f} x {m['depth'] * 100:.1f} cm "
          f"(width x height x depth), from a {report['size_from']} {report['size_axis']}")
    for c in report["conflicts"]:
        print(f"! the {c['source']} {c['axis']} of {c['metres'] * 100:.1f} cm does not fit this size")
    for w in report["warnings"]:
        print(f"! {w}")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "doctor":
        return doctor.report(doctor.run_checks())
    try:
        return build_command(args)
    except (ValueError, OSError, RuntimeError) as error:
        print(f"photo2object: {error}", file=sys.stderr)
        return 1
