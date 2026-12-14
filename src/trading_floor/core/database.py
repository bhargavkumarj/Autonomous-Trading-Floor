"""SQLite storage for accounts (one JSON blob per trader) and the activity log.

The MCP servers, scheduler and dashboard are separate processes, so each call
opens its own connection.
"""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator

from trading_floor.config import DB_PATH

BUSY_TIMEOUT_MS = 5000


@contextmanager
def _connect(path: Path = DB_PATH) -> Iterator[sqlite3.Connection]:
    """WAL and a busy timeout let the processes read and write at the same time."""
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute(f"PRAGMA busy_timeout={BUSY_TIMEOUT_MS}")
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db(path: Path = DB_PATH) -> None:
    with _connect(path) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS accounts (name TEXT PRIMARY KEY, account TEXT)")
        conn.execute(
            """CREATE TABLE IF NOT EXISTS logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                datetime DATETIME,
                type TEXT,
                message TEXT
            )"""
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_logs_name_id ON logs (name, id)")


init_db()


def write_account(name: str, account: dict[str, Any]) -> None:
    with _connect() as conn:
        conn.execute(
            """INSERT INTO accounts (name, account) VALUES (?, ?)
               ON CONFLICT(name) DO UPDATE SET account=excluded.account""",
            (name.lower(), json.dumps(account)),
        )


def read_account(name: str) -> dict[str, Any] | None:
    """None if the trader has no account yet."""
    with _connect() as conn:
        row = conn.execute("SELECT account FROM accounts WHERE name = ?", (name.lower(),)).fetchone()
    return json.loads(row[0]) if row else None


def write_log(name: str, kind: str, message: str) -> None:
    """``kind`` is the span type, or "account" for a balance change."""
    with _connect() as conn:
        conn.execute(
            "INSERT INTO logs (name, datetime, type, message) VALUES (?, ?, ?, ?)",
            (name.lower(), datetime.now().isoformat(), kind, message),
        )


def read_log(name: str, last_n: int = 10) -> list[tuple[str, str, str]]:
    """The last ``last_n`` lines, oldest first. Ordered by id because timestamps can tie."""
    with _connect() as conn:
        rows = conn.execute(
            "SELECT datetime, type, message FROM logs WHERE name = ? ORDER BY id DESC LIMIT ?",
            (name.lower(), last_n),
        ).fetchall()
    return list(reversed(rows))
