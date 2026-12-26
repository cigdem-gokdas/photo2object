# /// script
# requires-python = ">=3.10"
# dependencies = ["mcp>=2.3,<3"]
# ///
"""photo2object MCP server: check_setup and build_object, run in a full photo2object install.

The install is PHOTO2OBJECT_PROJECT (a clone where `uv sync --extra triposg` has run), or `photo2object` on PATH.
"""

from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
from pathlib import Path

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError  # the only kind whose words reach Claude

mcp = MCPServer("photo2object", instructions=(
    "Turns a photo of one object into a 3D model at its real size (GLB and .blend). Look at the photo first: you say "
    "what the object is and how big such things are; the tool makes the shape and scales it."))


def command() -> list[str]:
    if project := os.environ.get("PHOTO2OBJECT_PROJECT"):
        return ["uv", "run", "--project", str(Path(project).expanduser()), "--extra", "triposg", "photo2object"]
    if exe := shutil.which("photo2object"):
        return [exe]
    raise ToolError("photo2object is not installed: clone https://github.com/cigdem-gokdas/photo2object, run "
                    "`uv sync --extra triposg` in it and set PHOTO2OBJECT_PROJECT to that folder")


def run(args: list[str], timeout: int) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}      # this server's own environment stays here
    p = subprocess.Popen([*command(), *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env,
                         stdin=subprocess.DEVNULL, start_new_session=True)
    try:
        out, err = p.communicate(timeout=timeout)
    except BaseException:
        if os.name == "posix":
            os.killpg(p.pid, signal.SIGTERM)       # uv's child too: it holds the graphics card
        else:
            p.kill()
        raise
    return subprocess.CompletedProcess(p.args, p.returncode, out, err)


@mcp.tool()
def check_setup() -> str:
    """Is photo2object installed, and are Blender, the GPU and the disk good enough?"""
    done = run(["doctor"], 600)
    return (done.stdout or done.stderr).strip()


@mcp.tool()
def build_object(photo: str, out_dir: str | None = None, name: str | None = None, measured: list[str] | None = None,
                 product: list[str] | None = None, typical: list[str] | None = None, reference: str | None = None,
                 box: list[int] | None = None, seed: int = 42, reuse_shape: bool = False) -> dict:
    """Photo of one object -> model.glb, model.blend and preview.html at the real size. Takes a few minutes.

    Give at least one size; several check each other. The most trusted sets the scale: measured, product, reference,
    typical. Sizes are "axis=length" with the axis width, height or depth and a unit: "height=75cm".
    photo: path of the photo.
    out_dir: folder for the results (default: photo2object/<photo name> next to the photo).
    name: the object's name in Blender.
    measured: only what the user measured or stated.
    product: published dimensions of this exact model; have the source at hand.
    typical: ranges for such things, e.g. ["height=8cm..11cm"].
    reference: a thing of known size on the same surface as the object: "card=x0,y0,x1,y1" with the two ends of its
        longest side in the photo's pixels; a4, a5, letter, card, or a length such as "30cm=...". "upright card=..."
        when it stands or is held beside the object.
    box: [left, top, right, bottom] in the photo's pixels, when several things stand out.
        Pixels are those of the upright photo at its full size: you may see a smaller copy, so find out the photo's
        width and height and scale what you read off.
    seed: another number is another try at the shape.
    reuse_shape: keep the shape of the last run in out_dir and change only size and name.
    """
    source = Path(photo).expanduser().resolve()
    if not source.is_file():
        raise ToolError(f"no such photo: {source}")
    out = Path(out_dir).expanduser().resolve() if out_dir else source.parent / "photo2object" / source.stem
    args = ["build", str(source), "-o", str(out), "--seed", str(seed), "--json"]
    for option, values in (("--measured", measured), ("--product", product), ("--typical", typical)):
        for value in values or []:
            args.append(f"{option}={value}")
    if name:
        args.append(f"--name={name}")
    if reference:
        args.append(f"--reference={reference}")
    if box:
        args.append("--box=" + ",".join(map(str, box)))
    if reuse_shape:
        args += ["--shape", str(out / "raw.glb")]
    done = run(args, 3600)
    if done.returncode:
        raise ToolError("\n".join(done.stderr.strip().splitlines()[-8:]))
    return json.loads(done.stdout)


if __name__ == "__main__":
    mcp.run()
