"""From where was the photo taken? The shape comes back standing straight, whatever the view was; the camera is found by
turning it until its outline fits the cut-out."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

AZIMUTHS = np.arange(-90, 91, 15)        # degrees; the generated shape faces +z, the photo is taken from its front half
ELEVATIONS = (-5, 10, 25, 40, 55)
DISTANCES = (2.5, 5.0)                   # in units of the object's size: a phone close by, a longer lens
GRID = 96                                # pixels of the outlines compared


@dataclass(frozen=True)
class Camera:
    azimuth: float          # degrees, 0 = the shape's front, positive = towards its +x side
    elevation: float        # degrees above the horizon
    distance: float         # from the shape's middle, in units of its largest radius
    middle: tuple[float, float, float]
    radius: float
    scale: float = 1.0      # pixels per unit of the image plane at the middle's depth
    cx: float = 0.0
    cy: float = 0.0
    iou: float = 0.0        # how well the outlines agree, 0-1

    def rotation(self) -> np.ndarray:
        a, e = np.radians([self.azimuth, self.elevation])
        back = np.array([np.sin(a) * np.cos(e), np.sin(e), np.cos(a) * np.cos(e)])      # from the object to the camera
        right = np.array([np.cos(a), 0.0, -np.sin(a)])
        return np.stack([right, np.cross(back, right), back])

    def plane(self, P: np.ndarray) -> np.ndarray:
        """x right, y down, in units of the object's size at its middle; and the depth away from the camera."""
        q = (np.asarray(P, float) - self.middle) / self.radius @ self.rotation().T
        depth = self.distance - q[:, 2]
        near = self.distance / np.maximum(depth, 0.05)
        return np.c_[q[:, 0] * near, -q[:, 1] * near, depth]

    def px(self, P: np.ndarray) -> np.ndarray:
        """(x, y) in the photo and the depth."""
        q = self.plane(P)
        return np.c_[q[:, 0] * self.scale + self.cx, q[:, 1] * self.scale + self.cy, q[:, 2]]

    def unit_per_px(self) -> float:
        """Length in the shape's units that one pixel covers at the shape's middle."""
        return self.radius / self.scale

    def on_floor(self, x: float, y: float, floor: float) -> np.ndarray | None:
        """The point at height `floor` that the photo shows at (x, y); None if the camera looks too flat along it."""
        eye = self.seen_from()
        ray = np.array([(x - self.cx) / self.scale, (self.cy - y) / self.scale, -self.distance]) @ self.rotation()
        ray /= np.linalg.norm(ray)
        return eye + (floor - eye[1]) / ray[1] * ray if ray[1] < -0.12 else None

    def seen_from(self) -> np.ndarray:
        """Where the camera stands, in the shape's units."""
        return np.asarray(self.middle) + self.radius * self.distance * self.rotation()[2]


def outline(q: np.ndarray, n: int = GRID) -> tuple[np.ndarray, float, np.ndarray]:
    """Filled outline of dense points in an n x n frame round their box; the frame's scale and corner."""
    from scipy.ndimage import binary_closing, binary_fill_holes

    lo, hi = q.min(0), q.max(0)
    k = (n - 5) / max((hi - lo).max(), 1e-9)
    at = lo - ((n - 1) / k - (hi - lo)) / 2
    i = np.rint((q - at) * k).astype(int).clip(0, n - 1)
    m = np.zeros((n, n), bool)
    m[i[:, 1], i[:, 0]] = True
    m = binary_closing(np.pad(m, 3), iterations=2)[3:-3, 3:-3]
    # only pinholes between points are filled: the hole in a mug's handle is part of its look
    holes = binary_fill_holes(m) & ~m
    if holes.any():
        from scipy.ndimage import label

        lab, _ = label(holes)
        small = np.bincount(lab.ravel()) < 5
        m |= small[lab] & holes
    return m, k, at


def _iou(a: np.ndarray, b: np.ndarray) -> float:
    return float((a & b).sum() / max((a | b).sum(), 1))


def fit_camera(points: np.ndarray, alpha: np.ndarray) -> Camera:
    """points: dense samples of the shape's surface, y up, front +z. alpha: the cut-out, (H, W) 0-1."""
    from scipy.optimize import minimize

    P = np.asarray(points, float)
    if len(P) > 30000:
        P = P[np.random.default_rng(0).choice(len(P), 30000, replace=False)]
    middle = (P.min(0) + P.max(0)) / 2
    radius = float(np.linalg.norm(P - middle, axis=1).max())
    ys, xs = np.nonzero(alpha > 0.5)
    if len(xs) < 50:
        raise ValueError("there is no object in the cut-out")
    want, k_photo, at_photo = outline(np.c_[xs, ys].astype(float))

    def look(a, e, d):
        cam = Camera(float(a), float(e), float(d), tuple(middle), radius)
        got, k, at = outline(cam.plane(P)[:, :2])
        return cam, _iou(got, want), k, at

    def cost(v):
        a, e, d = v[0] * 30, v[1] * 30, np.exp(v[2])
        if not (-100 < a < 100 and -30 < e < 85 and 1.6 < d < 20):
            return 2.0
        # a chair seen from the left or from the right behind has one outline: prefer the plainer view
        return 1 - look(a, e, d)[1] + 2e-4 * abs(a) + 2e-4 * abs(e - 15)

    starts = sorted((cost([a / 30, e / 30, np.log(d)]), a, e, d)
                    for a in AZIMUTHS for e in ELEVATIONS for d in DISTANCES)
    around = np.array([[0, 0, 0], [0.25, 0, 0], [0, 0.25, 0], [0, 0, 0.3]])
    best = min((minimize(cost, v, method="Nelder-Mead", options={
        "xatol": 0.01, "fatol": 5e-4, "maxiter": 90, "initial_simplex": v + around})
        for v in (np.array([a / 30, e / 30, np.log(d)]) for _, a, e, d in starts[:4])), key=lambda r: r.fun)
    cam, iou, k, at = look(best.x[0] * 30, best.x[1] * 30, np.exp(best.x[2]))
    # one frame lies on the other: photo = (plane - at) * k / k_photo + at_photo
    scale = k / k_photo
    return Camera(cam.azimuth, cam.elevation, cam.distance, cam.middle, cam.radius, float(scale),
                  float(at_photo[0] - at[0] * scale), float(at_photo[1] - at[1] * scale), iou)
