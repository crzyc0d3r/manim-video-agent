#!/usr/bin/env python3
"""Run the MCP-powered agent end to end on a topic prompt.

Usage:
    python cli.py "Explain the Pythagorean theorem"
    python cli.py --backend ollama --model llama3.1 "Explain gradient descent"
"""

from __future__ import annotations

import argparse
import json

from agent.llm_backend import MockManimScriptBackend, OllamaBackend
from agent.loop import Agent
from mcp_client.client import call_tool_sync, list_tools_sync


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("task", nargs="?", default="Explain the Pythagorean theorem")
    parser.add_argument("--backend", choices=["mock", "ollama"], default="mock")
    parser.add_argument("--model", default="llama3.1", help="model name, only used with --backend ollama")
    args = parser.parse_args()

    print("Discovering tools from the MCP server...")
    tools = list_tools_sync()
    for t in tools:
        print(f"  - {t.name}: {t.description}")

    tool_map = {t.name: (lambda script, _name=t.name: call_tool_sync(_name, script=script)) for t in tools}

    model = OllamaBackend(model=args.model) if args.backend == "ollama" else MockManimScriptBackend()

    agent = Agent(model=model, tools=tool_map)
    print(f"\nRunning agent on task: {args.task!r}\n")
    result = agent.run(args.task)

    print("=== Result ===")
    print(result.output)
    print("\n=== Summary ===")
    print(json.dumps(result.get_summary(), indent=2))


if __name__ == "__main__":
    main()
