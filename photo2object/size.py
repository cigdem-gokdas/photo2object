"""How big is the object really? Every answer keeps its source and its uncertainty.

An image-to-3D model returns a shape without a unit. One known length along one axis is enough to scale it.
"""

from __future__ import annotations

import math
import re
from collections.abc import Sequence
from dataclasses import dataclass
from enum import IntEnum

from .camera import Camera

METRES = {"mm": 0.001, "cm": 0.01, "m": 1.0, "in": 0.0254, "ft": 0.3048}


SHAPE_ERROR = 0.1            # a made shape's proportions are off by about this much


class Source(IntEnum):
    """Where a length comes from, most trusted first."""

    MEASURED = 1   # the user said so
    PRODUCT = 2    # published dimensions of the exact model
    REFERENCE = 3  # compared with something of known size in the photo (A4 sheet, bank card)
    TYPICAL = 4    # what such objects usually measure


@dataclass(frozen=True)
class Evidence:
    """A length along one axis of the object: best value and plausible range, in metres."""

    axis: str
    metres: float
    low: float
    high: float
    source: Source

    def __post_init__(self) -> None:
        if self.axis not in ("width", "height", "depth"):
            raise ValueError(f"unknown axis: {self.axis!r}")
        if not (0 < self.low <= self.metres <= self.high < math.inf):
            raise ValueError("a size needs 0 < low <= metres <= high")


@dataclass(frozen=True)
class Size:
    scale: float  # multiply the model by this to get metres
    used: Evidence
    conflicts: tuple[Evidence, ...]  # evidence that does not fit the chosen size: worth asking the user


def parse_length(text: str) -> float:
    """'75 cm', '0,75 m' or '29.5in' in metres. A bare number is refused: the unit must not be guessed."""
    m = re.fullmatch(r"\s*(\d+(?:[.,]\d+)?)\s*(mm|cm|m|in|ft)\s*", text.lower())
    if not m or float(m[1].replace(",", ".")) == 0:
        raise ValueError(f"not a length: {text!r} (write it like '75 cm')")
    return float(m[1].replace(",", ".")) * METRES[m[2]]


def fit(model: dict[str, float], evidence: Sequence[Evidence]) -> Size:
    """Uniform scale from the most trusted evidence; the rest only checks it.

    `model`: the model's extents by axis, in its own units. The shape is never stretched.
    """
    if not evidence:
        raise ValueError("nothing is known about the size")
    used = min(evidence, key=lambda e: (e.source, (e.high - e.low) / e.metres))
    if any(not 0 < model[e.axis] < math.inf for e in evidence):
        raise ValueError("the model is flat along an axis that has a size")
    unit = model[used.axis]
    scale, low, high = used.metres / unit, used.low / unit, used.high / unit
    conflicts = tuple(
        e for e in evidence
        if e is not used and (e.low > model[e.axis] * high * (1 + SHAPE_ERROR)
                              or e.high < model[e.axis] * low * (1 - SHAPE_ERROR)))
    return Size(scale, used, conflicts)


# things of standard size: longest side, shortest side, in metres
KNOWN = {"a4": (0.297, 0.210), "a5": (0.210, 0.148), "letter": (0.2794, 0.2159), "card": (0.0856, 0.05398)}
REFERENCE_ERROR = 0.12       # share, when it lies on the same surface: the shape and the camera are estimates
UPRIGHT_ERROR = 0.2          # share, when it only is about as far away as the object


@dataclass(frozen=True)
class Reference:
    """Something of known size next to the object: its longest side, and where that ends in the photo."""

    metres: float
    ends: tuple[tuple[float, float], tuple[float, float]]    # in the photo's own pixels
    upright: bool = False                                    # beside the object, not lying on the same surface

    def evidence(self, height: float, camera: Camera, floor: float, px: float = 1.0) -> Evidence:
        """height, floor: of the model, in its own units. px: pixels of the camera's picture in one of the photo's."""
        a, b = (tuple(v * px for v in end) for end in self.ends)
        lying = None if self.upright else [camera.on_floor(*a, floor), camera.on_floor(*b, floor)]
        if lying and all(p is not None for p in lying):
            length, error = math.dist(*lying), REFERENCE_ERROR
        else:
            length, error = math.dist(a, b) * camera.unit_per_px(), UPRIGHT_ERROR
        found = height / length * self.metres
        return Evidence("height", found, found * (1 - error), found * (1 + error), Source.REFERENCE)


def parse_evidence(text: str, source: Source) -> Evidence:
    """'height=75cm' or, as a range, 'height=70cm..80cm'."""
    axis, _, value = text.partition("=")
    axis = axis.strip().lower()
    low, _, high = value.partition("..")
    a = parse_length(low)
    b = parse_length(high) if high else a
    if source is Source.TYPICAL and not high:
        raise ValueError(f"a typical size is a range, such as {axis}=70cm..80cm")
    return Evidence(axis, math.sqrt(a * b), min(a, b), max(a, b), source)


def parse_reference(text: str) -> Reference:
    """'card=120,340,260,428': the known thing, or its length, and the two ends of its longest side in pixels.
    'upright card=...' when it stands or is held beside the object instead of lying on the same surface."""
    name, _, ends = text.partition("=")
    try:
        x0, y0, x1, y1 = (float(v) for v in ends.split(","))
    except ValueError:
        raise ValueError(f"not a reference: {text!r} (write it like card=120,340,260,428)") from None
    key = name.strip().lower()
    upright = key.startswith("upright ")
    key = key.removeprefix("upright ").strip()
    metres = KNOWN[key][0] if key in KNOWN else parse_length(key)
    if math.hypot(x1 - x0, y1 - y0) < 10:
        raise ValueError("the reference is too small in the photo")
    return Reference(metres, ((x0, y0), (x1, y1)), upright)
