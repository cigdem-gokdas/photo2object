"""Cut-out -> shape without a unit, with TripoSG on the local GPU."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

PAD = 0.1                    # TripoSG expects the object on white with a tenth of its size round it
OCTREE_DEPTH = 9
SCRAP = 0.002                # loose pieces with a smaller share of the surface are noise


class ShapeError(RuntimeError):
    pass


def condition(rgb: np.ndarray, alpha: np.ndarray) -> Image.Image:
    ys, xs = np.nonzero(alpha > 0.02)
    box = np.s_[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    a = alpha[box][..., None]
    crop = Image.fromarray(((rgb[box] * a + 1 - a) * 255 + 0.5).astype(np.uint8))
    side = round(max(crop.size) * (1 + 2 * PAD))
    out = Image.new("RGB", (side, side), (255, 255, 255))
    out.paste(crop, ((side - crop.width) // 2, (side - crop.height) // 2))
    return out


def generate(image: Image.Image, out: Path, seed: int = 42, steps: int = 50, guidance: float = 7.0) -> Path:
    try:
        import torch
        import trimesh

        from . import weights
        from .tsg.pipeline import extract, image_features, load_networks, sample
    except ImportError as error:
        raise ShapeError(f"the shape model is not installed ({error}): run `uv sync --extra triposg`") from error
    if not torch.cuda.is_available():
        raise ShapeError("TripoSG needs an NVIDIA GPU (see `photo2object doctor`)")
    net = load_networks(weights.triposg())
    latents = sample(net, image_features(net, image), seed=seed, steps=steps, guidance=guidance)
    v, f = extract(net, latents, depth=OCTREE_DEPTH)
    del net, latents
    torch.cuda.empty_cache()
    mesh = tidy(trimesh.Trimesh(v, f, process=False))
    if not len(mesh.faces):
        raise ShapeError("no shape came out of this photo: try another one or another --seed")
    mesh.export(out)
    return out


def tidy(mesh):
    """Without the crumbs that float beside a generated shape."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    mesh.merge_vertices()
    F, n = mesh.faces, len(mesh.vertices)
    e = np.r_[F[:, :2], F[:, 1:]]
    lab = connected_components(coo_matrix((np.ones(len(e)), e.T), shape=(n, n)), directed=False)[1][F[:, 0]]
    area = np.bincount(lab, mesh.area_faces)
    mesh.update_faces(area[lab] > SCRAP * area.sum())
    mesh.remove_unreferenced_vertices()
    return mesh
