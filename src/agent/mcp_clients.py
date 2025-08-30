# src/agent/mcp_clients.py
from __future__ import annotations
import asyncio
from typing import Any, Dict

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

class MCPFacade:
    """Fire-and-forget stdio client per call (simple & robust on Windows)."""

    def __init__(self, atlas_path: str, common_path: str):
        self.atlas_path = atlas_path
        self.common_path = common_path

    def start(self) -> None:
        # No-op (we spawn a short-lived stdio server per call)
        return

    def stop(self) -> None:
        # No-op
        return

    def _get_path(self, server: str) -> str:
        if server.upper() == "ATLAS":
            return self.atlas_path
        if server.upper() == "COMMON":
            return self.common_path
        raise ValueError(f"Unknown server: {server}")

    async def _acall(self, server: str, tool: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        path = self._get_path(server)
        cmd = "python" if path.endswith(".py") else "node"
        params = StdioServerParameters(command=cmd, args=[path], env=None)
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.call_tool(tool, arguments)
                payload = {"content": []}
                for c in result.content:
                    # Normalize to simple dicts
                    if hasattr(c, "text"):
                        payload["content"].append({"type": "text", "text": c.text})
                    elif hasattr(c, "data"):
                        payload["content"].append({"type": "json", "data": c.data})
                    else:
                        payload["content"].append({"type": "raw", "value": str(c)})
                return payload

    def call(self, server: str, tool: str, **kwargs) -> Dict[str, Any]:
        # Each call runs its own short-lived server via asyncio.run
        return asyncio.run(self._acall(server, tool, kwargs))
