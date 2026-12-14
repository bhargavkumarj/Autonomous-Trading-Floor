"""MCP client for our own accounts server.

Reads a trader's account and strategy up front, so the agent does not spend turns
asking for them.
"""

from __future__ import annotations

import sys

import mcp
from mcp import StdioServerParameters
from mcp.client.stdio import stdio_client

from trading_floor.config import PROJECT_ROOT

SERVER_PARAMS = StdioServerParameters(
    command=sys.executable,
    args=["-m", "trading_floor.mcp_servers.accounts_server"],
    cwd=str(PROJECT_ROOT),
    env=None,
)


async def _read_resource(uri: str) -> str:
    async with stdio_client(SERVER_PARAMS) as streams:
        async with mcp.ClientSession(*streams) as session:
            await session.initialize()
            result = await session.read_resource(uri)
            return result.contents[0].text


async def read_accounts_resource(name: str) -> str:
    """The trader's full account state, as JSON."""
    return await _read_resource(f"accounts://accounts_server/{name}")


async def read_strategy_resource(name: str) -> str:
    """The trader's current strategy, in their own words."""
    return await _read_resource(f"accounts://strategy/{name}")
