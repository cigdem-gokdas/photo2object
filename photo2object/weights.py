"""Model files: downloaded on first use, pinned to a version."""

from __future__ import annotations

import hashlib
import os
import shutil
import sys
import urllib.request
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ModelFile:
    name: str
    url: str
    sha256: str


BIREFNET = ModelFile(
    "BiRefNet-general-bb_swin_v1_tiny-epoch_232.onnx",
    "https://github.com/danielgatis/rembg/releases/download/v0.0.0/BiRefNet-general-bb_swin_v1_tiny-epoch_232.onnx",
    "5600024376f572a557870a5eb0afb1e5961636bef4e1e22132025467d0f03333")
TRIPOSG_REPO, TRIPOSG_REVISION = "VAST-AI/TripoSG", "2c1c516d22d58db486a058d98d31bb6177344e06"


def cache_dir() -> Path:
    """Override with PHOTO2OBJECT_HOME."""
    if env := os.environ.get("PHOTO2OBJECT_HOME"):
        return Path(env).expanduser()
    return Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "photo2object"


def fetch(model: ModelFile) -> Path:
    path = cache_dir() / "models" / model.name
    if path.exists():                                # it only gets this name once its checksum was right
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    print(f"photo2object: downloading {model.name}", file=sys.stderr)
    part = path.with_name(f"{path.name}.{os.getpid()}.part")
    digest = hashlib.sha256()
    try:
        ask = urllib.request.Request(model.url, headers={"User-Agent": "photo2object"})
        with urllib.request.urlopen(ask, timeout=60) as r, open(part, "wb") as f:
            while chunk := r.read(1 << 20):
                f.write(chunk)
                digest.update(chunk)
        if digest.hexdigest() != model.sha256:
            raise OSError(f"{model.name}: the download is damaged, try again")
        part.replace(path)
    finally:
        part.unlink(missing_ok=True)
    return path


def triposg() -> Path:
    """The pinned TripoSG weights in half precision; photo2avatar keeps the same files, which are used if there."""
    base = os.environ.get("PHOTO2AVATAR_HOME")
    sibling = (Path(base) if base else cache_dir().parent / "photo2avatar") / "weights" / "TripoSG-fp16"
    own = cache_dir() / "weights" / "TripoSG-fp16"
    for d in (own, sibling):
        if (d / ".complete").is_file() and (d / ".complete").read_text().strip() == TRIPOSG_REVISION:
            return d
    from huggingface_hub import snapshot_download

    raw = cache_dir() / "weights" / "TripoSG"
    print("photo2object: downloading the TripoSG weights (7.5 GB, MIT)", file=sys.stderr)
    snapshot_download(TRIPOSG_REPO, revision=TRIPOSG_REVISION, local_dir=raw)
    shutil.rmtree(own, ignore_errors=True)
    _halve(raw, own)
    (own / ".complete").write_text(TRIPOSG_REVISION)
    shutil.rmtree(raw)
    return own


def _halve(src: Path, dst: Path) -> None:
    """Copy a folder of weights with every floating-point tensor in fp16, one tensor at a time."""
    from safetensors import safe_open
    from safetensors.torch import save_file

    for f in src.rglob("*"):
        rel = f.relative_to(src)
        if f.is_dir() or rel.parts[0] == ".cache":
            continue
        (dst / rel).parent.mkdir(parents=True, exist_ok=True)
        if f.suffix != ".safetensors":
            shutil.copy2(f, dst / rel)
            continue
        with safe_open(f, framework="pt") as sf:
            tensors = {}
            for k in sf.keys():
                t = sf.get_tensor(k)
                tensors[k] = t.half() if t.is_floating_point() else t
            save_file(tensors, dst / rel, metadata=sf.metadata())
