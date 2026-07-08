"""Optional cloud deployment: wrap the agent in an Amazon Bedrock AgentCore app.

Not required to run this project locally (see ``cli.py``). This mirrors
the pattern of adding a managed runtime around an existing agent with a
few lines: initialize the runtime app, define the agent exactly as
before, and register one entrypoint function that receives user input and
returns the agent's response. The same shape works for any agent
framework (Strands Agents, LangChain, LangGraph, CrewAI, or -- as here --
this project's own minimal ``Agent``), since AgentCore only cares about
the entrypoint's input/output contract, not how the agent itself is built.

Requires the ``bedrock-agentcore`` package and valid AWS credentials with
Bedrock AgentCore access -- neither of which this project assumes you
have. Not imported by ``cli.py``; run only if you actually want to
deploy.
"""

from __future__ import annotations

try:
    from bedrock_agentcore.runtime import BedrockAgentCoreApp
except ImportError as exc:  # pragma: no cover - optional dependency
    raise SystemExit(
        "This deployment stub requires the bedrock-agentcore package and AWS "
        "credentials with Bedrock AgentCore access.\n"
        "  pip install bedrock-agentcore\n"
        "It is not required to run the rest of this project locally."
    ) from exc

from agent.llm_backend import MockManimScriptBackend
from agent.loop import Agent
from mcp_client.client import call_tool_sync, list_tools_sync

app = BedrockAgentCoreApp()


def _build_agent() -> Agent:
    tools = list_tools_sync()
    tool_map = {t.name: (lambda script, _name=t.name: call_tool_sync(_name, script=script)) for t in tools}
    return Agent(model=MockManimScriptBackend(), tools=tool_map)


@app.entrypoint
def invoke(payload: dict) -> dict:
    task = payload.get("prompt", "Explain the Pythagorean theorem")
    result = _build_agent().run(task)
    return {"result": result.output, "summary": result.get_summary()}


if __name__ == "__main__":
    app.run()
