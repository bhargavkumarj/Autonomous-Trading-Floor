"""The database path is read at import time, so it is set before importing ``trading_floor``."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

_TMP = Path(tempfile.mkdtemp(prefix="trading-floor-tests-"))
os.environ["TRADING_FLOOR_DB"] = str(_TMP / "test.db")
os.environ["TRADING_FLOOR_MEMORY_DIR"] = str(_TMP / "memory")
os.environ.setdefault("OPENAI_API_KEY", "test-key-not-used")
os.environ.pop("MASSIVE_API_KEY", None)  # use simulated prices

import pytest  # noqa: E402

from trading_floor.core.accounts import Account  # noqa: E402


@pytest.fixture
def account() -> Account:
    fresh = Account.get("tester")
    fresh.reset("A test strategy.")
    return fresh
