"""A trader: one agent with an account, a strategy and a researcher.

The researcher is a tool rather than a handoff, so it can never place trades and
its browsing stays out of the trader's context.
"""

from __future__ import annotations

import json
import logging
from contextlib import AsyncExitStack

from agents import Agent, Runner, Tool, trace

from trading_floor.agents.accounts_client import read_accounts_resource, read_strategy_resource
from trading_floor.agents.mcp_registry import researcher_mcp_servers, trader_mcp_servers
from trading_floor.agents.models import get_model
from trading_floor.agents.prompts import (
    rebalance_message,
    research_tool_description,
    researcher_instructions,
    trade_message,
    trader_instructions,
)
from trading_floor.config import DEFAULT_MODEL, MAX_TURNS
from trading_floor.observability.tracing import make_trace_id

logger = logging.getLogger(__name__)


def build_researcher(mcp_servers: list, model_name: str) -> Agent:
    return Agent(
        name="Researcher",
        instructions=researcher_instructions(),
        model=get_model(model_name),
        mcp_servers=mcp_servers,
    )


def build_researcher_tool(mcp_servers: list, model_name: str) -> Tool:
    return build_researcher(mcp_servers, model_name).as_tool(
        tool_name="Researcher", tool_description=research_tool_description()
    )


class Trader:
    """One named trader. Call ``run()`` once per cycle."""

    def __init__(self, name: str, lastname: str = "Trader", model_name: str = DEFAULT_MODEL) -> None:
        self.name = name
        self.lastname = lastname
        self.model_name = model_name
        self.agent: Agent | None = None
        #: Alternates: hunt for new positions, then rebalance the existing ones.
        self.do_trade = True

    def create_agent(self, trader_servers: list, researcher_servers: list) -> Agent:
        self.agent = Agent(
            name=self.name,
            instructions=trader_instructions(self.name),
            model=get_model(self.model_name),
            tools=[build_researcher_tool(researcher_servers, self.model_name)],
            mcp_servers=trader_servers,
        )
        return self.agent

    async def get_account_report(self) -> str:
        """The account as JSON, without the time series, which would grow the prompt on every run."""
        account = json.loads(await read_accounts_resource(self.name))
        account.pop("portfolio_value_time_series", None)
        return json.dumps(account)

    async def run_agent(self, trader_servers: list, researcher_servers: list) -> None:
        self.create_agent(trader_servers, researcher_servers)
        strategy = await read_strategy_resource(self.name)
        account = await self.get_account_report()
        message = (
            trade_message(self.name, strategy, account)
            if self.do_trade
            else rebalance_message(self.name, strategy, account)
        )
        await Runner.run(self.agent, message, max_turns=MAX_TURNS)

    async def run_with_mcp_servers(self) -> None:
        async with AsyncExitStack() as stack:
            trader_servers = [await stack.enter_async_context(s) for s in trader_mcp_servers()]
            researcher_servers = [
                await stack.enter_async_context(s) for s in researcher_mcp_servers(self.name)
            ]
            await self.run_agent(trader_servers, researcher_servers)

    async def run_with_trace(self) -> None:
        """The trader's name goes in the trace id so spans can be matched to a trader later."""
        trace_name = f"{self.name}-trading" if self.do_trade else f"{self.name}-rebalancing"
        with trace(trace_name, trace_id=make_trace_id(self.name.lower())):
            await self.run_with_mcp_servers()

    async def run(self) -> None:
        """One scheduled cycle. Logs errors instead of raising, so one trader cannot stop the others."""
        try:
            await self.run_with_trace()
        except Exception as error:
            logger.exception("Trader %s failed this cycle: %s", self.name, error)
        finally:
            self.do_trade = not self.do_trade
