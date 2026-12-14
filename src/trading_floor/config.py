"""Every environment-driven setting in one place.

The original course code called ``load_dotenv(override=True)`` in nine modules;
here the environment is read once, at import.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(override=True)

PACKAGE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_DIR.parent.parent

# absolute, because several processes open it from different directories
DB_PATH = Path(os.getenv("TRADING_FLOOR_DB", PROJECT_ROOT / "accounts.db")).resolve()

MEMORY_DIR = Path(os.getenv("TRADING_FLOOR_MEMORY_DIR", PROJECT_ROOT / "memory")).resolve()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
MASSIVE_API_KEY = os.getenv("MASSIVE_API_KEY")  # live market data; simulator used without it
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")  # researcher web search
PUSHOVER_USER = os.getenv("PUSHOVER_USER")
PUSHOVER_TOKEN = os.getenv("PUSHOVER_TOKEN")

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
GROK_API_KEY = os.getenv("GROK_API_KEY")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"
GROK_BASE_URL = "https://api.x.ai/v1"
GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "gpt-5.4-mini")

# a different model per trader; needs the provider keys above
USE_MANY_MODELS = os.getenv("USE_MANY_MODELS", "false").strip().lower() == "true"

RUN_EVERY_N_MINUTES = int(os.getenv("RUN_EVERY_N_MINUTES", "60"))
RUN_EVEN_WHEN_MARKET_IS_CLOSED = (
    os.getenv("RUN_EVEN_WHEN_MARKET_IS_CLOSED", "false").strip().lower() == "true"
)

INITIAL_BALANCE = float(os.getenv("INITIAL_BALANCE", "10000"))
# half-spread, charged on both buys and sells
SPREAD = float(os.getenv("SPREAD", "0.002"))

# max turns for one trader run
MAX_TURNS = int(os.getenv("MAX_TURNS", "30"))

# the first npx/uvx download can take a minute
MCP_TIMEOUT_SECONDS = int(os.getenv("MCP_TIMEOUT_SECONDS", "120"))


def using_live_market_data() -> bool:
    return bool(MASSIVE_API_KEY)


def push_configured() -> bool:
    return bool(PUSHOVER_USER and PUSHOVER_TOKEN)
