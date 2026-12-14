"""Which MCP servers each agent gets, and how they are launched.

  trader     -> accounts, push, market data (ours or Massive's)
  researcher -> fetch, Tavily search, libSQL knowledge graph

Our own servers start with ``sys.executable`` so they use the same virtualenv as the parent.
"""

from __future__ import annotations

import sys

from agents.mcp import MCPServerStdio, create_static_tool_filter

from trading_floor.config import (
    MASSIVE_API_KEY,
    MCP_TIMEOUT_SECONDS,
    MEMORY_DIR,
    PROJECT_ROOT,
    TAVILY_API_KEY,
)


#: A server of ours, run as a module by this very interpreter.
def _own_server(module: str) -> dict:
    return {
        "command": sys.executable,
        "args": ["-m", f"trading_floor.mcp_servers.{module}"],
        "cwd": str(PROJECT_ROOT),
    }


def _market_params() -> dict:
    """Massive's market data server when a key is set, otherwise ours."""
    if MASSIVE_API_KEY:
        return {
            "command": "uvx",
            "args": ["--from", "git+https://github.com/massive-com/mcp_massive@v0.10.0", "mcp_massive"],
            "env": {"MASSIVE_API_KEY": MASSIVE_API_KEY},
        }
    return _own_server("market_server")


def trader_mcp_servers() -> list[MCPServerStdio]:
    params = [_own_server("accounts_server"), _own_server("push_server"), _market_params()]
    return [MCPServerStdio(p, client_session_timeout_seconds=MCP_TIMEOUT_SECONDS) for p in params]


def researcher_mcp_servers(name: str) -> list[MCPServerStdio]:
    """Page fetch, web search, and a knowledge graph stored in one file per trader."""
    MEMORY_DIR.mkdir(parents=True, exist_ok=True)

    fetch = MCPServerStdio(
        {"command": "uvx", "args": ["--with", "mcp<2", "mcp-server-fetch"]},
        client_session_timeout_seconds=MCP_TIMEOUT_SECONDS,
    )
    servers = [fetch]
    if TAVILY_API_KEY:
        search = MCPServerStdio(
            {"command": "npx", "args": ["-y", "tavily-mcp@latest"], "env": {"TAVILY_API_KEY": TAVILY_API_KEY}},
            client_session_timeout_seconds=MCP_TIMEOUT_SECONDS,
            tool_filter=create_static_tool_filter(allowed_tool_names=["tavily_search"]),
        )
        servers.append(search)
    memory = MCPServerStdio(
        {
            "command": "npx",
            "args": ["-y", "mcp-memory-libsql"],
            "env": {"LIBSQL_URL": f"file:{MEMORY_DIR / f'{name.lower()}.db'}"},
        },
        client_session_timeout_seconds=MCP_TIMEOUT_SECONDS,
    )
    servers.append(memory)
    return servers
