"""Share prices from Massive if ``MASSIVE_API_KEY`` is set, otherwise simulated."""

from __future__ import annotations

import logging
from typing import Callable

from massive import RESTClient

from trading_floor.config import MASSIVE_API_KEY
from trading_floor.core.market_simulator import simulated_price

logger = logging.getLogger(__name__)


def _last_trade(client: RESTClient, symbol: str) -> float:
    return float(client.get_last_trade(symbol).price)


def _snapshot(client: RESTClient, symbol: str) -> float:
    snapshot = client.get_snapshot_ticker("stocks", symbol)
    return float(snapshot.min.close or snapshot.prev_day.close)


def _previous_close(client: RESTClient, symbol: str) -> float:
    return float(client.get_previous_close_agg(symbol)[0].close)


# freshest first; cheaper Massive plans reject the earlier calls
_PRICE_METHODS: list[Callable[[RESTClient, str], float]] = [_last_trade, _snapshot, _previous_close]
_plan_tier = 0


def get_share_price(symbol: str) -> float:
    if MASSIVE_API_KEY:
        try:
            return get_share_price_live(symbol)
        except Exception as error:
            logger.warning("Massive API unavailable (%s); using a simulated price", error)
    return simulated_price(symbol)


def get_share_price_live(symbol: str) -> float:
    """Try each price source in turn, starting with the one that last worked."""
    global _plan_tier
    client = RESTClient(MASSIVE_API_KEY)
    for tier in range(_plan_tier, len(_PRICE_METHODS)):
        try:
            price = _PRICE_METHODS[tier](client, symbol)
            _plan_tier = tier
            return price
        except Exception:
            continue
    raise RuntimeError(f"No Massive price available for {symbol}")


def is_market_open() -> bool:
    """Also true on simulated data, or if Massive is unreachable."""
    if not MASSIVE_API_KEY:
        return True
    try:
        return RESTClient(MASSIVE_API_KEY).get_market_status().market == "open"
    except Exception:
        return True
