"""A trader's cash, holdings, transactions and strategy.

Trades are checked here, not in the prompt, so an agent cannot overspend or sell
shares it does not hold.
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from pydantic import BaseModel

from trading_floor.config import INITIAL_BALANCE, SPREAD
from trading_floor.core.database import read_account, write_account, write_log
from trading_floor.core.market import get_share_price


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class Transaction(BaseModel):
    """One executed trade. Quantity is negative for a sale."""

    symbol: str
    quantity: int
    price: float
    timestamp: str
    rationale: str

    def total(self) -> float:
        """Positive when buying, negative when selling."""
        return self.quantity * self.price

    def __repr__(self) -> str:
        side = "BUY" if self.quantity > 0 else "SELL"
        return f"{side} {abs(self.quantity)} {self.symbol} @ {self.price:.2f}"


class Account(BaseModel):
    name: str
    balance: float
    strategy: str
    holdings: dict[str, int]
    transactions: list[Transaction]
    portfolio_value_time_series: list[tuple[str, float]]

    @classmethod
    def get(cls, name: str) -> "Account":
        """Load an account, creating a funded one on first use."""
        fields = read_account(name.lower())
        if not fields:
            fields = {
                "name": name.lower(),
                "balance": INITIAL_BALANCE,
                "strategy": "",
                "holdings": {},
                "transactions": [],
                "portfolio_value_time_series": [],
            }
            write_account(name, fields)
        return cls(**fields)

    def save(self) -> None:
        write_account(self.name.lower(), self.model_dump())

    def reset(self, strategy: str = "") -> None:
        self.balance = INITIAL_BALANCE
        self.strategy = strategy
        self.holdings = {}
        self.transactions = []
        self.portfolio_value_time_series = []
        self.save()

    def deposit(self, amount: float) -> None:
        if amount <= 0:
            raise ValueError("Deposit amount must be positive.")
        self.balance += amount
        self.save()

    def withdraw(self, amount: float) -> None:
        if amount > self.balance:
            raise ValueError("Insufficient funds for withdrawal.")
        self.balance -= amount
        self.save()

    def buy_shares(self, symbol: str, quantity: int, rationale: str) -> str:
        """Raises ValueError if the trade is not allowed; the agent sees it as a tool error."""
        if quantity <= 0:
            raise ValueError("Quantity to buy must be positive.")
        price = get_share_price(symbol)
        if price == 0:
            raise ValueError(f"Unrecognized symbol {symbol}")

        buy_price = price * (1 + SPREAD)
        total_cost = buy_price * quantity
        if total_cost > self.balance:
            raise ValueError(
                f"Insufficient funds: {quantity} {symbol} costs {total_cost:,.2f} "
                f"but the balance is {self.balance:,.2f}."
            )

        self.holdings[symbol] = self.holdings.get(symbol, 0) + quantity
        self.balance -= total_cost
        self.transactions.append(
            Transaction(
                symbol=symbol, quantity=quantity, price=buy_price, timestamp=_now(), rationale=rationale
            )
        )
        self.save()
        write_log(self.name, "account", f"Bought {quantity} of {symbol}")
        return "Completed. Latest details:\n" + self.report()

    def sell_shares(self, symbol: str, quantity: int, rationale: str) -> str:
        if quantity <= 0:
            raise ValueError("Quantity to sell must be positive.")
        held = self.holdings.get(symbol, 0)
        if held < quantity:
            raise ValueError(f"Cannot sell {quantity} shares of {symbol}; only {held} held.")

        sell_price = get_share_price(symbol) * (1 - SPREAD)
        self.holdings[symbol] -= quantity
        if self.holdings[symbol] == 0:
            del self.holdings[symbol]
        self.balance += sell_price * quantity
        self.transactions.append(
            Transaction(
                symbol=symbol, quantity=-quantity, price=sell_price, timestamp=_now(), rationale=rationale
            )
        )
        self.save()
        write_log(self.name, "account", f"Sold {quantity} of {symbol}")
        return "Completed. Latest details:\n" + self.report()

    def calculate_portfolio_value(self) -> float:
        return self.balance + sum(
            get_share_price(symbol) * quantity for symbol, quantity in self.holdings.items()
        )

    def calculate_profit_loss(self, portfolio_value: float | None = None) -> float:
        """Value of holdings minus net cash spent on them, so deposits do not count as profit."""
        if portfolio_value is None:
            portfolio_value = self.calculate_portfolio_value()
        net_spend = sum(transaction.total() for transaction in self.transactions)
        return portfolio_value - net_spend - self.balance

    def get_holdings(self) -> dict[str, int]:
        return self.holdings

    def get_profit_loss(self) -> float:
        return self.calculate_profit_loss()

    def list_transactions(self) -> list[dict[str, Any]]:
        return [transaction.model_dump() for transaction in self.transactions]

    def report(self) -> str:
        """The account as JSON. Also records the current value in the time series."""
        portfolio_value = self.calculate_portfolio_value()
        self.portfolio_value_time_series.append((_now(), portfolio_value))
        self.save()
        data = self.model_dump()
        data["total_portfolio_value"] = portfolio_value
        data["total_profit_loss"] = self.calculate_profit_loss(portfolio_value)
        write_log(self.name, "account", "Retrieved account details")
        return json.dumps(data)

    def get_strategy(self) -> str:
        write_log(self.name, "account", "Retrieved strategy")
        return self.strategy

    def change_strategy(self, strategy: str) -> str:
        """Called by the agent to replace its own strategy."""
        self.strategy = strategy
        self.save()
        write_log(self.name, "account", "Changed strategy")
        return "Changed strategy"
