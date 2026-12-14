"""The four traders and the scheduler that runs them.

They share the same tools and market; only the strategy differs. With
``USE_MANY_MODELS=true`` each one also uses a different model.
"""

from __future__ import annotations

import asyncio
import logging

from agents import add_trace_processor

from trading_floor.agents.trader import Trader
from trading_floor.config import (
    DEFAULT_MODEL,
    RUN_EVEN_WHEN_MARKET_IS_CLOSED,
    RUN_EVERY_N_MINUTES,
    USE_MANY_MODELS,
)
from trading_floor.core.market import is_market_open
from trading_floor.observability.tracing import SQLiteLogTracer

logger = logging.getLogger(__name__)

NAMES = ["Warren", "George", "Ray", "Cathie"]
LASTNAMES = ["Patience", "Bold", "Systematic", "Crypto"]

if USE_MANY_MODELS:
    MODEL_NAMES = ["gpt-5.5", "deepseek-v4-flash", "gemini-3.5-flash", "grok-4.3"]
    SHORT_MODEL_NAMES = ["GPT 5.5", "DeepSeek V4", "Gemini 3.5 Flash", "Grok 4.3"]
else:
    MODEL_NAMES = [DEFAULT_MODEL] * len(NAMES)
    SHORT_MODEL_NAMES = [DEFAULT_MODEL] * len(NAMES)


def create_traders() -> list[Trader]:
    return [
        Trader(name, lastname, model_name)
        for name, lastname, model_name in zip(NAMES, LASTNAMES, MODEL_NAMES)
    ]


async def run_one_cycle(traders: list[Trader]) -> None:
    """Run every trader once, concurrently."""
    await asyncio.gather(*(trader.run() for trader in traders))


async def run_once() -> None:
    add_trace_processor(SQLiteLogTracer())
    traders = create_traders()
    logger.info("Trading floor single cycle starting: %d traders (%s)", len(traders), ", ".join(NAMES))
    if RUN_EVEN_WHEN_MARKET_IS_CLOSED or is_market_open():
        await run_one_cycle(traders)
    else:
        logger.info("Market is closed, skipping this cycle")
    logger.info("Trading floor single cycle completed.")


async def run_forever() -> None:
    add_trace_processor(SQLiteLogTracer())
    traders = create_traders()
    logger.info("Trading floor starting: %d traders, every %d minutes", len(traders), RUN_EVERY_N_MINUTES)
    while True:
        if RUN_EVEN_WHEN_MARKET_IS_CLOSED or is_market_open():
            await run_one_cycle(traders)
        else:
            logger.info("Market is closed, skipping this cycle")
        await asyncio.sleep(RUN_EVERY_N_MINUTES * 60)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(levelname)-7s %(message)s")
    try:
        asyncio.run(run_forever())
    except KeyboardInterrupt:
        logger.info("Trading floor stopped.")


if __name__ == "__main__":
    main()
