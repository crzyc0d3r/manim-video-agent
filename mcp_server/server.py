"""MCP server exposing a single tool: render a Manim scene script.

Run standalone for debugging:

    python -m mcp_server.server

Normally this is launched as a subprocess by ``mcp_client/client.py`` over
stdio, the same way an agent framework's MCP client would connect to any
other MCP server.

The tool writes the generated script to ``scenes/<slug>.py`` and, if the
``manim`` CLI is installed, attempts to render it to an actual video. If
``manim`` isn't installed (it has heavy system dependencies -- Cairo,
Pango, sometimes LaTeX -- that this project does not assume you have),
the tool still succeeds: it reports that the script was generated and
gives you the exact command to render it yourself once Manim is set up.
"""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

from mcp.server.fastmcp import FastMCP

SCENES_DIR = Path(__file__).resolve().parent.parent / "scenes"

mcp = FastMCP("manim-video-agent")


def _extract_class_name(script: str) -> str:
    match = re.search(r"class (\w+)\(Scene\)", script)
    return match.group(1) if match else "GeneratedScene"


def _extract_slug(script: str) -> str:
    class_name = _extract_class_name(script)
    return re.sub(r"(?<!^)(?=[A-Z])", "_", class_name).lower()


@mcp.tool()
def render_manim_scene(script: str) -> str:
    """Save a Manim scene script and render it to video if Manim is installed.

    Args:
        script: Full Python source for a module defining exactly one
            ``manim.Scene`` subclass.

    Returns:
        A human-readable status message: where the script was saved, and
        either that the video was rendered (with its path) or that Manim
        isn't available and how to render the saved script manually.
    """
    SCENES_DIR.mkdir(parents=True, exist_ok=True)
    slug = _extract_slug(script)
    script_path = SCENES_DIR / f"{slug}.py"
    script_path.write_text(script)

    class_name = _extract_class_name(script)
    manim_bin = shutil.which("manim")

    if manim_bin is None:
        return (
            f"Saved scene script to {script_path} (class {class_name}). "
            "The 'manim' CLI is not installed in this environment, so no video "
            f"was rendered. Install it (pip install manim) and run: "
            f"manim -ql {script_path} {class_name}"
        )

    try:
        result = subprocess.run(
            [manim_bin, "-ql", str(script_path), class_name],
            cwd=str(SCENES_DIR),
            capture_output=True,
            text=True,
            timeout=120,
        )
    except (subprocess.TimeoutExpired, OSError) as exc:
        return f"Saved scene script to {script_path}, but rendering failed to start: {exc}"

    if result.returncode == 0:
        return f"Saved scene script to {script_path} and rendered {class_name} successfully."
    return (
        f"Saved scene script to {script_path}, but 'manim' exited with an error:\n"
        f"{result.stderr[-500:]}"
    )


if __name__ == "__main__":
    mcp.run()
