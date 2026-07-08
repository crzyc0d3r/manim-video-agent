import re

from mcp_server.server import SCENES_DIR, render_manim_scene

SAMPLE_SCRIPT = '''
from manim import Scene, Text, Write


class PythagoreanTheorem(Scene):
    def construct(self):
        self.play(Write(Text("a^2 + b^2 = c^2")))
'''


def test_render_tool_saves_script_and_reports_missing_manim_gracefully():
    result = render_manim_scene(SAMPLE_SCRIPT)
    assert "PythagoreanTheorem" in result
    saved_path = SCENES_DIR / "pythagorean_theorem.py"
    assert saved_path.exists()
    assert saved_path.read_text() == SAMPLE_SCRIPT
    # Either it rendered, or it told us why not -- either way it must not
    # silently do nothing.
    assert "Saved scene script" in result


def test_extract_class_name_and_slug_from_generated_script():
    from mcp_server.server import _extract_class_name, _extract_slug

    assert _extract_class_name(SAMPLE_SCRIPT) == "PythagoreanTheorem"
    assert re.fullmatch(r"[a-z_]+", _extract_slug(SAMPLE_SCRIPT))
