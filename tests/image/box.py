"""Draws a photo of a box and the box's own mesh, for a build that needs no GPU: python box.py <folder>."""
import sys
from pathlib import Path

import trimesh
from PIL import Image, ImageDraw

out = Path(sys.argv[1])
im = Image.new("RGB", (900, 900), (235, 235, 235))
ImageDraw.Draw(im).rectangle((300, 200, 600, 700), fill=(170, 40, 40))
im.save(out / "box.jpg")
trimesh.creation.box((0.6, 1.0, 0.6)).subdivide().subdivide().export(out / "raw.glb")
