"""Colour for the shape: the photo where the camera saw it, the other half of a symmetric object, and for the rest the
colours of the nearest seen surface that faces the same way; a back takes those of the front."""

from __future__ import annotations

import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates
from scipy.spatial import cKDTree

from .camera import Camera

EDGE_PX = 3.0                # photo pixels inside the cut-out's edge where the background still shines through
GRAZING = (0.12, 0.35)       # cosine to the camera below which the photo is stretched
SYMMETRY = 0.985             # share of the surface whose mirror image lies on the surface, from which it is symmetric


def sstep(a: float, b: float, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def seen(P: np.ndarray, N: np.ndarray, cam: Camera, alpha: np.ndarray, dense: np.ndarray) -> tuple:
    """How well the photo shows each point (0-1), and where. dense: samples of the whole surface, to hide behind."""
    h, w = alpha.shape
    at = cam.px(P)
    to = cam.seen_from() - P
    cos = (N * to).sum(1) / np.linalg.norm(to, axis=1)
    # the depth nearest to the camera, on a grid coarse enough for the samples to close it
    all_ = cam.px(dense)
    cell = max(2.0, 2.2 * np.sqrt(np.ptp(all_[:, 0]) * np.ptp(all_[:, 1]) / len(all_) * 2))
    lo = np.floor(all_[:, :2].min(0) / cell).astype(int) - 1
    size = np.floor(all_[:, :2].max(0) / cell).astype(int) - lo + 3
    front = np.full(size[0] * size[1], np.inf)
    i = np.floor(all_[:, :2] / cell).astype(int) - lo
    np.minimum.at(front, i[:, 0] * size[1] + i[:, 1], all_[:, 2])
    i = (np.floor(at[:, :2] / cell).astype(int) - lo).clip(0, size - 1)
    slope = 1 / np.maximum(cos, 0.15)
    behind = at[:, 2] - front[i[:, 0] * size[1] + i[:, 1]] - 1.5 * cell / cam.scale * slope
    inside = distance_transform_edt(alpha > 0.5)
    deep = map_coordinates(inside, [at[:, 1], at[:, 0]], order=1, cval=0.0)
    ok = sstep(*GRAZING, cos) * sstep(0.5, EDGE_PX, deep) * (behind < 0.02)
    ok[(at[:, 0] < 0) | (at[:, 1] < 0) | (at[:, 0] > w - 1) | (at[:, 1] > h - 1)] = 0
    return ok, at[:, :2]


def mirror(dense: np.ndarray) -> float | None:
    """The x of the plane that maps the shape onto itself, or None."""
    lo, hi = dense.min(0), dense.max(0)
    size = float(np.linalg.norm(hi - lo))
    tree = cKDTree(dense)
    best = (0.0, None)
    for x in (lo[0] + hi[0]) / 2 + size * np.linspace(-0.01, 0.01, 5):
        q = dense[:: max(1, len(dense) // 4000)] * [-1, 1, 1] + [2 * x, 0, 0]
        best = max(best, (float((tree.query(q)[0] < 0.015 * size).mean()), x))
    return best[1] if best[0] >= SYMMETRY else None


def paint(pos: np.ndarray, nrm: np.ndarray, rgb: np.ndarray, alpha: np.ndarray, cam: Camera, dense: np.ndarray
          ) -> tuple[np.ndarray, dict]:
    """The texture. pos, nrm: (S, S, 3) surface point and normal of each texel, NaN where there is none; rgb, alpha: the
    photo 0-1. Also returns what share of the surface came from where."""
    size = pos.shape[0]
    on = np.isfinite(pos[..., 0])
    P, N = pos[on].astype(float), nrm[on].astype(float)
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    w, at = seen(P, N, cam, alpha, dense)

    def look(at):
        yx = [at[:, 1], at[:, 0]]
        return np.stack([map_coordinates(rgb[..., k], yx, order=1, mode="nearest") for k in range(3)], 1)

    colour = look(at)
    share = {"photo": float((w > 0.5).mean()), "mirror": 0.0}
    x = mirror(dense)
    if x is not None:
        wm, at = seen(P * [-1, 1, 1] + [2 * x, 0, 0], N * [-1, 1, 1], cam, alpha, dense)
        take = wm * (1 - w)
        share["mirror"] = float((take > 0.5).mean())
        colour = (colour * w[:, None] + look(at) * take[:, None]) / np.maximum(w + take, 1e-6)[:, None]
        w = w + take
    good = np.nonzero(w > 0.9)[0]
    if len(good) < 100:
        raise ValueError("the photo does not fit the shape: none of its surface was seen")
    rest = np.nonzero(w < 0.999)[0]
    rng = np.random.default_rng(0)
    few = good if len(good) < 6000 else rng.choice(good, 6000, replace=False)
    reach = float(np.linalg.norm(dense.max(0) - dense.min(0)))
    # near in space, above all in height, as bands run round a mug; and turned the same way: a table's underside is no
    # leg. A back looks like a front: the one at the same place across the object, or else the nearest
    P, N = P.copy(), N.copy()
    back = np.nonzero(N[:, 2] < 0)[0]
    N[back, 2] *= -1
    across = P[back] * [1, 1, -1] + [0, 0, dense[:, 2].min() + dense[:, 2].max()]
    there = cKDTree(dense).query(across, distance_upper_bound=0.02 * reach, workers=-1)[0] < np.inf
    P[back[there]] = across[there]
    near = np.array([1, 2.5, 1]) / reach
    tree = cKDTree(np.c_[P[few] * near, 0.25 * N[few]])
    for r in np.array_split(rest, len(rest) // 200_000 + 1):        # in parts: all at once needs gigabytes
        d, j = tree.query(np.c_[P[r] * near, 0.25 * N[r]], k=64, workers=-1)
        k = np.exp(-((d - d[:, :1]) / 0.04) ** 2) * (1 - d / (d[:, -1:] + 1e-9)) + 1e-9
        fill = (colour[few[j]] * k[..., None]).sum(1) / k.sum(1)[:, None]
        colour[r] = colour[r] * w[r, None] + fill * (1 - w[r, None])
    img = np.zeros((size, size, 3))
    img[on] = colour
    soft = np.zeros((size, size))
    soft[on] = 1 - w
    # the guessed part is even; averaged only over texels that belong to the surface
    mass = gaussian_filter(on.astype(float), 3) + 1e-6
    even = np.stack([gaussian_filter(img[..., c] * on, 3) for c in range(3)], -1) / mass[..., None]
    img = img * (1 - soft[..., None]) + even * soft[..., None]
    iy, ix = distance_transform_edt(~on, return_indices=True)[1]
    share["guessed"] = max(0.0, 1 - share["photo"] - share["mirror"])
    return img[iy, ix].clip(0, 1), {k: round(v, 3) for k, v in share.items()}
