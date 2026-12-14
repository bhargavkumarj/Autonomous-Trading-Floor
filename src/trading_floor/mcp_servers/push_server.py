"""MCP server that sends push notifications through Pushover.

    python -m trading_floor.mcp_servers.push_server
"""

from __future__ import annotations

import logging

import requests
from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, Field

from trading_floor.config import PUSHOVER_TOKEN, PUSHOVER_USER, push_configured

logger = logging.getLogger(__name__)

PUSHOVER_URL = "https://api.pushover.net/1/messages.json"
TIMEOUT_SECONDS = 10

mcp = FastMCP("push_server")


class PushArgs(BaseModel):
    message: str = Field(description="A brief message to push")


@mcp.tool()
def push(args: PushArgs) -> str:
    """Send a push notification with this brief message"""
    if not push_configured():
        logger.info("Push (not configured, logged only): %s", args.message)
        return "Push notification skipped: Pushover is not configured."
    try:
        response = requests.post(
            PUSHOVER_URL,
            data={"user": PUSHOVER_USER, "token": PUSHOVER_TOKEN, "message": args.message},
            timeout=TIMEOUT_SECONDS,
        )
        response.raise_for_status()
    except requests.RequestException as error:
        # the trades already happened, so a failed push should not fail the run
        logger.warning("Push notification failed: %s", error)
        return f"Push notification failed: {error}"
    return "Push notification sent"


if __name__ == "__main__":
    mcp.run(transport="stdio")
