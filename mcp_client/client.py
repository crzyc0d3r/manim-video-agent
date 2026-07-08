"""A minimal synchronous MCP client wrapper.

The agent loop wants a plain synchronous ``list_tools_sync()`` /
``call_tool_sync()`` interface (mirroring the ergonomics of Strands
Agents' MCP integration); the underlying ``mcp`` SDK client is async.
This module spawns ``mcp_server/server.py`` as a subprocess over stdio
and adapts it to a sync interface with ``asyncio.run``.

This is the piece that makes the agent "MCP-powered": tools available to
the agent are discovered *from the running server* via ``list_tools()``,
not hardcoded into the agent's source.
"""

from __future__ import annotations

import asyncio
import sys
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List

from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

SERVER_MODULE = "mcp_server.server"


@dataclass
class ToolSpec:
    name: str
    description: str


@asynccontextmanager
async def _session():
    params = StdioServerParameters(command=sys.executable, args=["-m", SERVER_MODULE])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            yield session


async def _list_tools_async() -> List[ToolSpec]:
    async with _session() as session:
        result = await session.list_tools()
        return [ToolSpec(name=t.name, description=t.description or "") for t in result.tools]


async def _call_tool_async(tool_name: str, arguments: Dict[str, Any]) -> str:
    async with _session() as session:
        result = await session.call_tool(tool_name, arguments=arguments)
        parts = []
        for block in result.content:
            text = getattr(block, "text", None)
            if text:
                parts.append(text)
        return "\n".join(parts) if parts else str(result)


def list_tools_sync() -> List[ToolSpec]:
    """Discover tools exposed by the MCP server, synchronously."""
    return asyncio.run(_list_tools_async())


def call_tool_sync(tool_name: str, **arguments: Any) -> str:
    """Invoke a tool on the MCP server and return its text result, synchronously."""
    return asyncio.run(_call_tool_async(tool_name, arguments))
