# ruff: noqa
"""Draws the README pictures, English in art/ and Turkish in art/tr: READMATH=... python3 tools/readme_art.py"""
import os
from pathlib import Path
os.chdir(Path(__file__).resolve().parent.parent)
import sys; from pathlib import Path
sys.path.insert(0, str(Path.home() / ".readmath"))      # the drawing style stays on the author's computer, see github.com/cigdem-gokdas/readmath
from readme_style_old import *
from readmath.maths import Scene, bezier, box, circle, ellipse, polygon, segment


def mug(t=1):
    """A mug, and a ruler that grows up beside it."""
    s = Scene((-1, -1.02, 1, .98), gap=.03)
    s.put(ellipse(.27, .32, .5, -.12) - ellipse(.15, .2, .5, -.12), 0, .1); s.put(box(.98, 1.24, .02, -.16, .1), 0, .3)
    s.put(box(.98, .26, .02, -.14, 0), 6, .2, gap=.015); s.put(ellipse(.49, .13, .02, .46), 2, .1); s.put(ellipse(.4, .085, .02, .46), 5, shade=.95, gap=.01)
    top = -.8 + 1.4 * max(t, .12); s.put(box(.2, top + .8, -.78, (top - .8) / 2, .02), 1, .05)
    for i in range(8):
        y = -.8 + .175 * (i + .5)
        if y < top - .03: s.put(box(.1 if i % 2 else .06, .03, -.72 if i % 2 else -.7, y, 0), 5, shade=.95, gap=0)
    if t > .9:
        for y in (.6, -.8): s.put(segment(-.66, y, -.52, y, .02), 1, shade=1, gap=.01)
    return s


T = {"en": dict(line="One photo of an object in. A 3D model at its real size out, ready for Blender.", note="it says where the size comes from",
                alt="photo2object. One photo of an object in, a 3D model at its real size out, ready for Blender. It says where the size comes from. A mug made of dots stands beside a ruler that grows to its height.",
                ex="The photo, the model, and the model from behind.", ex_alt="Two rows, a mug with a bank card and a chair: the photo on the left, the 3D model in the middle, the model from behind on the right",
                flow=(("Photo", "one object"), ("Cut-out", "BiRefNet"), ("Shape", "TripoSG"), ("Colour", "from the photo"), ("Real size", "in metres"), ("Model", "GLB and .blend"), ("What you know", "a length, a card")),
                flow_alt="From photo to model: cut-out with BiRefNet, shape with TripoSG, colour from the photo, then the real size from a length or a reference you give, and a GLB and .blend in metres"),
     "tr": dict(line="Bir eşyanın fotoğrafını ver, gerçek boyutunda 3B modelini al. Blender'a hazır.", note="boyutun nereden geldiğini söyler",
                alt="photo2object. Bir eşyanın fotoğrafını ver, gerçek boyutunda, Blender'a hazır 3B modelini al. Boyutun nereden geldiğini söyler. Noktalardan oluşan bir kupa, boyuna kadar uzayan bir cetvelin yanında duruyor.",
                ex="Fotoğraf, model ve modelin arkadan görünüşü.", ex_alt="İki satır, banka kartının yanında bir kupa ve bir sandalye: solda fotoğraf, ortada 3B model, sağda modelin arkası",
                flow=(("Fotoğraf", "tek eşya"), ("Kesim", "BiRefNet"), ("Şekil", "TripoSG"), ("Renk", "fotoğraftan"), ("Gerçek boyut", "metre"), ("Model", "GLB ve .blend"), ("Bildiğin ölçü", "uzunluk, kart")),
                flow_alt="Fotoğraftan modele: BiRefNet ile kesim, TripoSG ile şekil, fotoğraftan renk, sonra verdiğin uzunluk ya da referanstan gerçek boyut, en sonunda metre cinsinden GLB ve .blend")}
for lang, w in T.items():
    out = "art" if lang == "en" else "art/tr"
    save(hero("photo2object", w["line"], mug, w["note"], frames=5), "hero", (860, 300), (440, 480), w["alt"], out)
    pic("docs/examples.jpg", "examples", w["ex_alt"], out=out)
    at = (("photo", 0, 0), ("scissors", 1, 0), ("statue", 2, 0), ("brush", 3, 0), ("ruler", 4, 0), ("cube", 5, 0), ("card", 4, 1)); n = {k: (i, *x, c, r) for k, (i, c, r), x in zip("abcdefg", at, w["flow"])}
    save(architecture(n, [*zip("abcde", "bcdef"), ("g", "e")]), "flow", (860, 330), (440, 800), w["flow_alt"], out)
