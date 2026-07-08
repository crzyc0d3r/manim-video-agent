from agent.llm_backend import MockManimScriptBackend
from agent.loop import Agent


def fake_render_tool(script: str) -> str:
    assert "class " in script
    return "Saved scene script to scenes/fake.py (class Fake). manim CLI not installed."


def test_agent_run_calls_tool_and_finalizes():
    agent = Agent(model=MockManimScriptBackend(), tools={"render_manim_scene": fake_render_tool})
    result = agent.run("Explain the Pythagorean theorem")

    assert len(result.trace) == 1
    assert result.trace[0].tool_name == "render_manim_scene"
    assert "Saved scene script" in result.trace[0].result
    assert result.total_tokens > 0
    assert result.latency_ms >= 0
    summary = result.get_summary()
    assert summary["tool_calls"][0]["tool"] == "render_manim_scene"


def test_agent_raises_without_required_tool():
    agent = Agent(model=MockManimScriptBackend(), tools={})
    try:
        agent.run("anything")
        assert False, "expected RuntimeError"
    except RuntimeError:
        pass
