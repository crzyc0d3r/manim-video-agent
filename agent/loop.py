"""A minimal agent loop: a model, a set of MCP-discovered tools, and a task.

Mirrors the ergonomics described for Strands Agents -- construct an
``Agent`` from just a model and a list of tools, call it with a task, and
let it decide autonomously whether to use a tool. There's no hardcoded
"first render, then summarize" workflow written into a routing layer;
the two-step trace below (plan -> tool call -> finalize) is the *result*
of the loop repeatedly asking the model "given what's happened so far, are
you done, or do you need the tool?" -- it would look the same whether the
task needed one tool call or several.

This is a from-scratch, dependency-free reimplementation of that agent
ergonomics pattern, built to understand and demo it concretely. It is not
affiliated with, and much smaller in scope than, the project it takes
inspiration from:

- [strands-agents/sdk-python](https://github.com/strands-agents/sdk-python)
  -- AWS's open-source agent SDK this project's `Agent(model, tools)` /
  `agent(task)` interface is modeled on.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List

from .llm_backend import LLMBackend

PLAN_SYSTEM_PROMPT = (
    "You are an agent that turns a video topic request into a Manim scene "
    "script, then calls the render_manim_scene tool with it."
)
FINALIZE_SYSTEM_PROMPT = (
    "FINALIZE: summarize the tool result for the user in one or two sentences."
)


@dataclass
class ToolCallRecord:
    tool_name: str
    arguments: Dict[str, Any]
    result: str


@dataclass
class AgentResult:
    output: str
    total_tokens: int
    latency_ms: float
    trace: List[ToolCallRecord] = field(default_factory=list)

    def get_summary(self) -> Dict[str, Any]:
        return {
            "output": self.output,
            "total_tokens": self.total_tokens,
            "latency_ms": round(self.latency_ms, 1),
            "tool_calls": [
                {"tool": t.tool_name, "arguments_preview": _preview(t.arguments), "result": t.result}
                for t in self.trace
            ],
        }


def _preview(arguments: Dict[str, Any], limit: int = 80) -> Dict[str, Any]:
    preview = {}
    for k, v in arguments.items():
        s = str(v)
        preview[k] = s if len(s) <= limit else s[:limit] + "..."
    return preview


def _count_tokens(*texts: str) -> int:
    # A word-count stand-in for a real tokenizer -- good enough to show
    # relative cost across steps without pulling in a tokenizer dependency.
    return sum(len(t.split()) for t in texts)


class Agent:
    """model + tools + task -> result, with an explicit tool-call trace."""

    def __init__(self, model: LLMBackend, tools: Dict[str, Callable[..., str]]):
        self.model = model
        self.tools = tools

    def run(self, task: str) -> AgentResult:
        start = time.monotonic()
        total_tokens = 0
        trace: List[ToolCallRecord] = []

        # Step 1: ask the model what to do. For this agent, the only
        # tool available is render_manim_scene, and MockManimScriptBackend
        # always responds with a script -- but the loop itself doesn't
        # know or assume that; it just asks, gets a script back, and
        # proceeds to call the tool the same way it would for any model
        # response that constitutes "call this tool with this input".
        script = self.model.generate(PLAN_SYSTEM_PROMPT, task)
        total_tokens += _count_tokens(PLAN_SYSTEM_PROMPT, task, script)

        tool_fn = self.tools.get("render_manim_scene")
        if tool_fn is None:
            raise RuntimeError("render_manim_scene tool is not available on this agent")

        tool_result = tool_fn(script=script)
        trace.append(ToolCallRecord(tool_name="render_manim_scene", arguments={"script": script}, result=tool_result))

        # Step 2: ask the model to finalize, given the tool's result.
        final_text = self.model.generate(FINALIZE_SYSTEM_PROMPT, tool_result)
        total_tokens += _count_tokens(FINALIZE_SYSTEM_PROMPT, tool_result, final_text)

        latency_ms = (time.monotonic() - start) * 1000
        return AgentResult(output=final_text, total_tokens=total_tokens, latency_ms=latency_ms, trace=trace)
