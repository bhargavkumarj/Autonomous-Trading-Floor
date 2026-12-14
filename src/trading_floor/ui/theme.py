"""Colours and CSS for the dashboard."""

from __future__ import annotations

from enum import Enum


class Color(Enum):
    RED = "#dd0000"
    GREEN = "#00dd00"
    YELLOW = "#dddd00"
    BLUE = "#0000ee"
    MAGENTA = "#aa00dd"
    CYAN = "#00dddd"
    WHITE = "#87CEEB"


LOG_COLORS = {
    "trace": Color.WHITE,
    "agent": Color.CYAN,
    "function": Color.GREEN,
    "generation": Color.YELLOW,
    "response": Color.MAGENTA,
    "account": Color.RED,
}

CSS = """
.positive-pnl { color: green !important; font-weight: bold; }
.negative-pnl { color: red !important; font-weight: bold; }
.dataframe-fix-small .table-wrap { min-height: 150px; max-height: 150px; }
.dataframe-fix .table-wrap { min-height: 200px; max-height: 200px; }
footer { display: none !important; }
"""

# force dark mode
JS = """
function refresh() {
    const url = new URL(window.location);
    if (url.searchParams.get('__theme') !== 'dark') {
        url.searchParams.set('__theme', 'dark');
        window.location.href = url.href;
    }
}
"""
