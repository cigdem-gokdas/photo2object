"""A page with the model next to a person's outline, to see at once whether the size makes sense."""

from __future__ import annotations

import base64
import html
import json
from pathlib import Path

PAGE = Path(__file__).with_name("preview.html")


def write(path: Path, glb: Path, report: dict) -> Path:
    m = report["metres"]
    facts = f"{m['width'] * 100:.1f} × {m['height'] * 100:.1f} × {m['depth'] * 100:.1f} cm"
    page = PAGE.read_text(encoding="utf-8")
    for key, value in {"@NAME@": html.escape(report["name"]), "@FACTS@": facts,
                       "@FROM@": html.escape(f"{report['size_from']} {report['size_axis']}"),
                       "@METRES@": json.dumps(m), "@GLB@": base64.b64encode(glb.read_bytes()).decode()}.items():
        page = page.replace(key, value)
    path.write_text(page, encoding="utf-8")
    return path
