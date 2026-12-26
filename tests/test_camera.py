"""A known shape seen from a known place: the camera is found again, and the photo lands where it belongs."""

import numpy as np
import pytest
import trimesh

from photo2object.camera import Camera, fit_camera, outline
from photo2object.paint import mirror, paint


def chair():
    seat = trimesh.creation.box((0.9, 0.1, 0.9))
    back = trimesh.creation.box((0.9, 1.0, 0.1), trimesh.transformations.translation_matrix([0, 0.5, -0.4]))
    legs = [trimesh.creation.box((0.1, 0.9, 0.1), trimesh.transformations.translation_matrix([x, -0.45, z]))
            for x in (-0.4, 0.4) for z in (-0.4, 0.4)]
    return trimesh.util.concatenate([seat, back, *legs])


def photo_of(P, cam, size=400):
    from scipy.ndimage import binary_closing

    q = np.rint(cam.px(P)[:, :2]).astype(int)
    alpha = np.zeros((size, size), bool)
    alpha[q[:, 1], q[:, 0]] = True
    return binary_closing(alpha, iterations=2).astype(float)


@pytest.fixture(scope="module")
def scene():
    P, face = trimesh.sample.sample_surface(chair(), 200_000, seed=0)
    middle = (P.min(0) + P.max(0)) / 2
    cam = Camera(30, 20, 4.0, tuple(middle), float(np.linalg.norm(P - middle, axis=1).max()), 180, 200, 210)
    return P, chair().face_normals[face], cam, photo_of(P, cam)


def test_the_camera_is_found(scene):
    P, _, cam, alpha = scene
    got = fit_camera(P, alpha)
    assert got.iou > 0.93
    assert abs(got.azimuth - 30) < 8 and abs(got.elevation - 20) < 8
    assert np.linalg.norm(got.px(P)[:, :2] - cam.px(P)[:, :2], axis=1).mean() < 8


def test_an_empty_photo_is_refused(scene):
    with pytest.raises(ValueError, match="no object"):
        fit_camera(scene[0], np.zeros((50, 50)))


def test_a_hole_stays_a_hole():
    a = np.linspace(0, 2 * np.pi, 4000)
    ring = np.r_[[np.c_[np.cos(a), np.sin(a)] * r for r in np.linspace(0.6, 1, 30)]].reshape(-1, 2)
    m, _, _ = outline(ring)
    assert not m[48, 48] and m.sum() > 1500


def test_colours_come_from_the_photo_the_mirror_and_the_neighbours(scene):
    P, N, cam, alpha = scene
    rgb = np.zeros((*alpha.shape, 3)) + [0.8, 0.2, 0.2]
    n = 256
    i = np.random.default_rng(0).choice(len(P), n * n)
    img, share = paint(P[i].reshape(n, n, 3), N[i].reshape(n, n, 3), rgb, alpha, cam, P)
    assert np.abs(img - [0.8, 0.2, 0.2]).max() < 0.02
    assert share["photo"] > 0.2 and share["mirror"] > 0.02 and share["guessed"] > 0.1
    assert sum(share.values()) == pytest.approx(1, abs=0.01)


def test_symmetry():
    P = trimesh.sample.sample_surface(chair(), 100_000, seed=0)[0]
    assert abs(mirror(P)) < 0.02
    lopsided = trimesh.util.concatenate([chair(), trimesh.creation.box(
        (0.5, 0.5, 0.5), trimesh.transformations.translation_matrix([0.9, 0, 0]))])
    assert mirror(trimesh.sample.sample_surface(lopsided, 100_000, seed=0)[0]) is None
