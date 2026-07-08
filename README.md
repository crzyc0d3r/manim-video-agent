# manim-video-agent

An MCP-powered agent that turns a plain-language topic prompt into a
[Manim](https://www.manim.community/) explainer-video scene script,
using a minimal from-scratch agent loop, a real Model Context Protocol
server/client pair, and a pluggable model backend (a deterministic
offline mock by default, or a local Ollama model).

## Why

The pattern this project demonstrates: define an agent as just *a model
+ a set of tools + a task* -- no system prompt encoding a fixed
workflow, no hardcoded "step 1, step 2" routing logic. The agent decides
at runtime whether it needs a tool, which one, and when it's done. Tools
aren't hardcoded into the agent's source either -- they're discovered
from a running MCP server via `list_tools()`, the same way any
MCP-compatible agent framework would pull in tools from any MCP server.

Concretely:

- `mcp_server/server.py` is a real MCP server (built on the official
  `mcp` Python SDK) exposing one tool, `render_manim_scene`, which saves
  a Manim scene script and renders it if the `manim` CLI is installed.
- `mcp_client/client.py` spawns that server as a subprocess over stdio,
  discovers its tools, and exposes a synchronous `list_tools_sync()` /
  `call_tool_sync()` interface to the agent.
- `agent/loop.py` is a minimal agent loop: ask the model what to do,
  call the tool it asks for, feed the result back, ask the model to
  finalize. `agent/llm_backend.py` provides `MockManimScriptBackend`
  (default, offline, deterministic) and `OllamaBackend` (a real local
  model via a locally running Ollama server).
- `deploy/bedrock_agentcore_stub.py` shows the few extra lines needed to
  wrap the same agent in a managed cloud runtime, optional and not
  required to run anything else here.

This is a from-scratch, dependency-light reimplementation built to
understand and demo that agent-plus-MCP-tools pattern concretely. It is
not affiliated with, and much smaller in scope than, the projects it
takes inspiration from:

- [strands-agents/sdk-python](https://github.com/strands-agents/sdk-python)
  -- AWS's open-source agent SDK this project's `Agent(model, tools)` /
  `agent.run(task)` ergonomics are modeled on.
- [ManimCommunity/manim](https://github.com/ManimCommunity/manim) -- the
  animation engine (of 3Blue1Brown fame) the generated scene scripts
  target.
- [modelcontextprotocol/python-sdk](https://github.com/modelcontextprotocol/python-sdk)
  -- the official MCP SDK used for the real server/client in this
  project.

## How it works

```mermaid
flowchart LR
    CLI[cli.py] -->|task prompt| Agent[agent/loop.py<br/>Agent]

    Agent -->|"1. generate(plan_prompt, task)"| Backend[agent/llm_backend.py<br/>MockManimScriptBackend / OllamaBackend]
    Backend -->|Manim script| Agent

    Agent -->|"2. call_tool_sync('render_manim_scene', script)"| Client[mcp_client/client.py]
    Client <-->|stdio subprocess| Server[mcp_server/server.py<br/>FastMCP tool]
    Server -->|saves .py, renders if manim CLI present| Scenes[(scenes/*.py, media/)]
    Server -->|status text| Client
    Client -->|tool result| Agent

    Agent -->|"3. generate(finalize_prompt, tool_result)"| Backend
    Backend -->|summary text| Agent
    Agent -->|AgentResult| CLI
```

## Code map

| Path | Responsibility |
|---|---|
| `agent/llm_backend.py` | `LLMBackend` protocol; `MockManimScriptBackend` (default, deterministic, offline); `OllamaBackend` (real local model via Ollama's HTTP API). |
| `agent/loop.py` | `Agent`: the model-decides-what-to-do loop (plan -> tool call -> finalize), plus `AgentResult` with `total_tokens` / `latency_ms` / `get_summary()`. |
| `mcp_server/server.py` | Real MCP server (FastMCP) exposing `render_manim_scene`: saves a scene script under `scenes/` and renders it with the `manim` CLI if installed. |
| `mcp_client/client.py` | Spawns the server over stdio and adapts the async `mcp` client into synchronous `list_tools_sync()` / `call_tool_sync()`. |
| `cli.py` | Wires a backend + the MCP-discovered tools into an `Agent` and runs it on a task from the command line. |
| `deploy/bedrock_agentcore_stub.py` | Optional: wraps the same agent in a Bedrock AgentCore Runtime app with a single `@app.entrypoint`. Requires AWS credentials; not used by `cli.py`. |
| `scenes/` | Where generated Manim scene scripts are written (git-ignored; `.gitkeep` only). |
| `tests/` | The render tool's save/graceful-degradation behavior, the mock backend's script generation, and the agent loop's tool-call trace. |

## Run it

```bash
pip install -r requirements.txt

# Offline, no model server or API key needed:
python cli.py "Explain the Pythagorean theorem"

# With a real local model (requires `ollama serve` running and a pulled model):
python cli.py --backend ollama --model llama3.1 "Explain gradient descent"

pytest
```

If the `manim` CLI isn't installed, the tool still succeeds -- it saves
the generated scene script to `scenes/` and tells you the exact command
to render it yourself once Manim (and its system dependencies: Cairo,
Pango, and optionally LaTeX) are set up. `pip install manim` and re-run
the tool's reported command to actually produce a video.
