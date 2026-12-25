"""How big is the object really? Every answer keeps its source and its uncertainty.

An image-to-3D model returns a shape without a unit. One known length along one axis is enough to scale it.
"""

from __future__ import annotations

import math
import re
from collections.abc import Sequence
from dataclasses import dataclass
from enum import IntEnum

METRES = {"mm": 0.001, "cm": 0.01, "m": 1.0, "in": 0.0254, "ft": 0.3048}


class Source(IntEnum):
    """Where a length comes from, most trusted first."""

    MEASURED = 1   # the user said so
    PRODUCT = 2    # published dimensions of the exact model
    REFERENCE = 3  # compared with something of known size in the photo (A4 sheet, bank card)
    DEPTH = 4      # metric depth estimated from the photo
    TYPICAL = 5    # what such objects usually measure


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
        if e is not used and (e.low > model[e.axis] * high * (1 + 1e-9) or e.high < model[e.axis] * low * (1 - 1e-9))
    )
    return Size(scale, used, conflicts)
