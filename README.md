# Autonomous Trading Floor

Four AI agents that research the market and trade stocks on their own, using simulated money. Each trader has its own account, strategy and memory, and can change its strategy based on how its trades performed.

The traders are Warren (value), George (macro), Ray (systematic) and Cathie (crypto).

## How it works

1. A scheduler runs all four traders together every 60 minutes while the market is open.
2. Each trader asks a researcher agent to search the web and find ideas.
3. The trader buys or sells through the accounts MCP server.
4. Every trade is checked in Python before it is saved. If there is not enough cash or not enough shares, the trade is rejected and the agent sees the error.
5. Trades and agent activity are stored in SQLite and shown live on a dashboard.

The project has three MCP servers: accounts, market data and push notifications. The researcher also uses the Fetch, Tavily and libSQL memory servers.

**Tech used:** Python, OpenAI Agents SDK, MCP, FastAPI, Gradio, SQLite, TypeScript

## How to run

You need Python 3.12+, Node.js 18+, `uv` and an OpenAI API key.

```bash
cp .env.example .env              # add your OPENAI_API_KEY
uv sync
uv run trading-floor doctor       # checks that the setup is fine
uv run trading-floor reset        # creates the four accounts
uv run trading-floor run          # starts trading
```

Open the dashboard in another terminal:

```bash
uv run trading-floor dashboard
```

Only the OpenAI key is required. The other keys are optional:

- **Massive:** real market prices. Without it the prices are simulated and the market is always open.
- **Tavily:** web search for the researcher.
- **Pushover:** notifications on your phone. Without it they are only logged.

All the options are in `.env.example`.

There is also a web frontend. Start the API with `uv run trading-floor api`, then run `npm install && npm run dev` inside `frontend/`.

## Tests

```bash
uv run --extra dev pytest
```

30 tests cover the trade checks, the price simulator and the API. They don't call any model.

## Good to know

- The agents use paid API calls on every cycle, so stop the scheduler when you are done.
- No real money is involved. It is not connected to any real broker.

More details on the design are in [ARCHITECTURE.md](ARCHITECTURE.md).
