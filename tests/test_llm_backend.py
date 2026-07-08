from agent.llm_backend import MockManimScriptBackend


def test_mock_backend_generates_valid_looking_manim_scene():
    backend = MockManimScriptBackend()
    script = backend.generate("plan", "Explain the Pythagorean theorem")
    assert "class " in script
    assert "(Scene):" in script
    assert "def construct(self):" in script
    assert "Pythagorean theorem" in script


def test_mock_backend_finalize_branch():
    backend = MockManimScriptBackend()
    text = backend.generate("FINALIZE: summarize", "Saved scene script to x.py")
    assert "Saved scene script to x.py" in text
