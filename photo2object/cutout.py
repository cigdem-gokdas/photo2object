"""Cut the object out of the photo with BiRefNet (MIT)."""

from __future__ import annotations

import functools

import numpy as np
from PIL import Image, ImageOps
from scipy import ndimage

from . import weights

SIZE = 1024
MEAN, STD = np.array([0.485, 0.456, 0.406], np.float32), np.array([0.229, 0.224, 0.225], np.float32)
MARGIN = 0.15                # of a box's size: how far outside it the object may reach
MOST_PX = 2048               # the photo's longer side while working


class CutoutError(ValueError):
    pass


def open_photo(path) -> Image.Image:
    img = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    img.thumbnail((MOST_PX, MOST_PX))
    return img


@functools.lru_cache(maxsize=1)
def _session():
    import onnxruntime as ort

    ort.set_default_logger_severity(3)
    opts = ort.SessionOptions()
    opts.enable_cpu_mem_arena = False
    return ort.InferenceSession(str(weights.fetch(weights.BIREFNET)), opts, providers=["CPUExecutionProvider"])


def matte(img: Image.Image) -> np.ndarray:
    """What stands in front, 0-1, at the image's size."""
    x = np.asarray(img.resize((SIZE, SIZE), Image.BICUBIC), np.float32) / 255
    net = _session()
    out = net.run(None, {net.get_inputs()[0].name: ((x - MEAN) / STD).transpose(2, 0, 1)[None]})[0][0, 0]
    a = 1 / (1 + np.exp(-out.astype(np.float32)))
    return np.asarray(Image.fromarray(a).resize(img.size, Image.BILINEAR)).clip(0, 1)


def one_object(alpha: np.ndarray, box: tuple[int, int, int, int] | None = None) -> np.ndarray:
    """The matte of one object: the piece that fills most of `box` (x0, y0, x1, y1), or the largest."""
    lab, n = ndimage.label(alpha > 0.5)
    if not n:
        raise CutoutError("no object stands out in the photo: try a plain background and even light")
    count = np.bincount(lab.ravel())
    if box:
        x0, y0, x1, y1 = box
        count = np.bincount(lab[max(y0, 0):y1, max(x0, 0):x1].ravel(), minlength=n + 1)
        if count[1:].max(initial=0) == 0:
            raise CutoutError(f"nothing stands out inside the box {box}")
    count[0] = 0
    # soft edges belong to the piece they touch
    near = ndimage.binary_dilation(lab == count.argmax(), iterations=4)
    out = np.where(near & ((lab == 0) | (lab == count.argmax())), alpha, 0)
    if box:          # two things grown together are parted a little outside the box, which is rarely exact
        keep, (mx, my) = np.zeros_like(near), margins(box)
        keep[max(y0 - my, 0):y1 + my, max(x0 - mx, 0):x1 + mx] = True
        out = np.where(keep, out, 0)
    return out


def margins(box: tuple[int, int, int, int]) -> tuple[int, int]:
    return round(MARGIN * (box[2] - box[0])), round(MARGIN * (box[3] - box[1]))


def cut_by(alpha: np.ndarray, box: tuple[int, int, int, int]) -> bool:
    """Did the box (with its margin) cut through the object?"""
    m, (mx, my), (h, w) = alpha > 0.5, margins(box), alpha.shape
    x0, y0, x1, y1 = box[0] - mx, box[1] - my, box[2] + mx - 1, box[3] + my - 1
    return any(bool(line.mean() > 0.02) for inside, line in (
        (0 < x0 < w, m[:, max(x0, 0)]), (0 < y0 < h, m[max(y0, 0)]),
        (0 < x1 < w - 1, m[:, min(x1, w - 1)]), (0 < y1 < h - 1, m[min(y1, h - 1)])) if inside)


def touches_edge(alpha: np.ndarray) -> bool:
    """An object cut off by the photo's border: its real outline is unknown."""
    m = alpha > 0.5
    return bool(max(m[0].mean(), m[-1].mean(), m[:, 0].mean(), m[:, -1].mean()) > 0.02)
