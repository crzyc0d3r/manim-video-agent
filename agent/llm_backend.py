"""Pluggable model backends for the agent.

The agent loop (``agent/loop.py``) only depends on the small
``LLMBackend`` interface below -- swapping ``MockManimScriptBackend`` for
a real local model changes nothing else in the project.

``MockManimScriptBackend`` is the default: a deterministic, offline,
template-based "model" that turns a task description into a valid Manim
scene script. It exists so this project runs end to end with no local
model server and no API key. ``OllamaBackend`` shows how a real local
model (the setup the article this project is based on actually uses)
would be wired in instead.
"""

from __future__ import annotations

import re
import textwrap
from dataclasses import dataclass
from typing import Protocol


class LLMBackend(Protocol):
    def generate(self, system_prompt: str, user_prompt: str) -> str:
        """Return the model's text response to ``user_prompt``."""
        ...


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return slug[:40] or "scene"


@dataclass
class MockManimScriptBackend:
    """Deterministic, offline stand-in for a real LLM.

    Instead of actually reasoning about the requested topic, it fills a
    fixed Manim scene template with the topic text -- enough to exercise
    the full agent -> tool -> MCP server pipeline without needing a real
    model. The generated script is genuinely valid Manim code (a `Scene`
    subclass with a `construct` method), so the render tool downstream
    has something real to act on.
    """

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        if "FINALIZE" in system_prompt:
            return self._finalize_response(user_prompt)
        return self._manim_script(user_prompt)

    def _manim_script(self, task: str) -> str:
        class_name = "".join(w.capitalize() for w in _slugify(task).split("_"))[:40] or "GeneratedScene"
        title = task.strip().replace('"', "'")
        return textwrap.dedent(f'''\
            from manim import Scene, Text, Square, Triangle, Create, Write, FadeIn, UP, DOWN


            class {class_name}(Scene):
                """Auto-generated explainer scene for: {title}"""

                def construct(self):
                    title = Text("{title}", font_size=36).to_edge(UP)
                    self.play(Write(title))

                    shape_a = Triangle().scale(0.8).shift(DOWN * 0.5)
                    shape_b = Square().scale(0.6).next_to(shape_a, buff=1)

                    self.play(Create(shape_a))
                    self.play(FadeIn(shape_b))
                    self.wait(1)
            ''')

    def _finalize_response(self, tool_result_summary: str) -> str:
        return (
            "Generated a Manim scene script for the requested topic and rendered "
            f"it via the MCP tool. {tool_result_summary}"
        )


@dataclass
class OllamaBackend:
    """Real local-model backend, talking to a locally running Ollama server.

    Not used by default. Requires Ollama installed and its server running
    (``ollama serve``), plus a pulled model (e.g. ``ollama pull llama3.1``).
    """

    model: str = "llama3.1"
    base_url: str = "http://localhost:11434"

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        import requests  # local import: only needed for this backend

        response = requests.post(
            f"{self.base_url}/api/chat",
            json={
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "stream": False,
            },
            timeout=120,
        )
        response.raise_for_status()
        return response.json()["message"]["content"]
