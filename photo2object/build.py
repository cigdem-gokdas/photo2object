"""Photo -> cut-out -> shape -> camera -> texture -> real size -> model.glb, model.blend, preview.html, report.json."""

from __future__ import annotations

import json
import re
import time
from collections.abc import Callable, Sequence
from pathlib import Path

import numpy as np

from . import blender, cutout, shape
from .camera import fit_camera
from .paint import paint
from .size import Evidence, Reference, fit

FACES, TEXTURE = 40_000, 2048
AXES = ("width", "height", "depth")
POOR_FIT = 0.85


def build(photo: Path, out: Path, evidence: Sequence[Evidence] = (), reference: Reference | None = None,
          box: tuple[int, int, int, int] | None = None, name: str | None = None, seed: int = 42,
          shape_from: Path | None = None, say: Callable[[str], None] = lambda text: None) -> dict:
    """box: the object's place in the photo's own pixels, when several things stand out. shape_from: a raw.glb of an
    earlier run, to change only the size. Returns the report."""
    import trimesh
    from PIL import Image

    start = time.monotonic()
    if not evidence and not reference:
        raise ValueError("nothing says how big it is: give a measured, product or typical size, or a reference")
    name = re.sub(r"[^\w-]+", "-", name or photo.stem).strip("-") or "object"
    if photo.resolve().parent == out.resolve():
        raise ValueError("the results would mix with the photo: choose another output folder")
    out.mkdir(parents=True, exist_ok=True)
    say("cutting the object out")
    full = Image.open(photo).size
    img = cutout.open_photo(photo)
    k = max(img.size) / max(full)                     # turning by EXIF keeps the longer side
    box = tuple(round(x * k) for x in box) if box else None
    alpha = cutout.one_object(cutout.matte(img), box)
    rgb = np.asarray(img, np.float32) / 255
    warnings = []
    if box and cutout.cut_by(alpha, box):
        warnings.append("the object runs out of the given box and was cut there: give a wider box")
    if cutout.touches_edge(alpha):
        warnings.append("the object runs out of the photo: its shape and size are guesses there")
    Image.fromarray((np.dstack([rgb, alpha]) * 255 + 0.5).astype(np.uint8)).save(out / "cutout.png")

    raw = out / "raw.glb"
    if shape_from is None:
        say("making the shape")
        shape.generate(shape.condition(rgb, alpha), raw, seed=seed)
    elif shape_from.resolve() != raw.resolve():
        raw.write_bytes(shape_from.read_bytes())
    mesh = trimesh.load(raw, force="mesh", process=False)
    dense = trimesh.sample.sample_surface(mesh, 200_000, seed=0)[0]
    say("finding the camera")
    cam = fit_camera(dense, alpha)
    if cam.iou < POOR_FIT:
        warnings.append(f"the shape fits the photo's outline badly ({cam.iou:.2f}): check it, or try another seed")

    size = np.ptp(mesh.vertices, axis=0)
    model = dict(zip(AXES, map(float, size), strict=True))
    known = list(evidence)
    if reference:
        known.append(reference.evidence(model["height"], cam, float(mesh.vertices[:, 1].min()), k))
    chosen = fit(model, known)

    say("unwrapping and painting")
    blender.run("unwrap.py", raw, out, FACES, TEXTURE)
    with np.load(out / "texels.npz") as t:
        texture, seen = paint(t["pos"], t["nrm"], rgb, alpha, cam, dense)
    (out / "texels.npz").unlink()
    m = trimesh.load(out / "unwrapped.glb", force="mesh", process=False)
    (out / "unwrapped.glb").unlink()
    lo, hi = m.bounds
    normals = m.vertex_normals.copy()                 # new vertices forget them, and a file without is drawn in facets
    m.vertices = (m.vertices - [(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2]) * chosen.scale  # on the floor
    m.vertex_normals = normals
    m.visual = trimesh.visual.TextureVisuals(uv=m.visual.uv, material=trimesh.visual.material.PBRMaterial(
        name=name, baseColorTexture=Image.fromarray((texture * 255 + 0.5).astype(np.uint8)), metallicFactor=0.0,
        roughnessFactor=0.7))
    trimesh.Scene({name: m}).export(out / "model.glb", include_normals=True)
    say("saving the .blend")
    blender.run("finish.py", out / "model.glb", out / "model.blend", name)

    low, high = chosen.used.low / chosen.used.metres, chosen.used.high / chosen.used.metres
    metres = {a: round(v * chosen.scale, 4) for a, v in model.items()}
    report = {
        "name": name, "glb": str(out / "model.glb"), "blend": str(out / "model.blend"),
        "metres": metres,
        "range": {a: [round(v * low, 4), round(v * high, 4)] for a, v in metres.items()},
        "size_from": chosen.used.source.name.lower(), "size_axis": chosen.used.axis,
        "conflicts": [{"axis": e.axis, "metres": round(e.metres, 4), "source": e.source.name.lower()}
                      for e in chosen.conflicts],
        "camera": {"azimuth": round(cam.azimuth, 1), "elevation": round(cam.elevation, 1), "fit": round(cam.iou, 3)},
        "colour_from": seen, "faces": len(m.faces), "warnings": warnings,
        "seconds": round(time.monotonic() - start, 1),
    }
    from .preview import write

    report["preview"] = str(write(out / "preview.html", out / "model.glb", report))
    (out / "report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    return report
