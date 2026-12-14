"""Writes agent traces to the ``logs`` table for the dashboard.

A span knows its trace id but not its trader, so the name is put in the id:

    trace_warren0k3f9a2b...  ->  "warren"
"""

from __future__ import annotations

import secrets
import string

from agents import Span, Trace, TracingProcessor

from trading_floor.core.database import write_log

ALPHANUM = string.ascii_lowercase + string.digits
ID_LENGTH = 32  # required by the SDK
SEPARATOR = "0"  # never appears in a trader's name


def make_trace_id(tag: str) -> str:
    """``trace_<tag>0<random>``, 32 chars after the prefix."""
    tagged = tag + SEPARATOR
    if len(tagged) > ID_LENGTH:
        raise ValueError(f"Trace tag {tag!r} is too long to encode in a trace id.")
    suffix = "".join(secrets.choice(ALPHANUM) for _ in range(ID_LENGTH - len(tagged)))
    return f"trace_{tagged}{suffix}"


def _owner(trace_or_span: Trace | Span) -> str | None:
    """The trader's name, or None if the trace is not one of ours."""
    body = trace_or_span.trace_id.split("_", 1)[-1]
    return body.split(SEPARATOR)[0] if SEPARATOR in body else None


def _describe(span: Span, verb: str) -> tuple[str, str]:
    data = span.span_data
    kind = data.type if data else "span"
    parts = [verb]
    if data:
        parts += [
            str(value)
            for value in (getattr(data, "type", None), getattr(data, "name", None), getattr(data, "server", None))
            if value
        ]
    if span.error:
        parts.append(str(span.error))
    return kind, " ".join(parts)


class SQLiteLogTracer(TracingProcessor):
    def on_trace_start(self, trace: Trace) -> None:
        if name := _owner(trace):
            write_log(name, "trace", f"Started: {trace.name}")

    def on_trace_end(self, trace: Trace) -> None:
        if name := _owner(trace):
            write_log(name, "trace", f"Ended: {trace.name}")

    def on_span_start(self, span: Span) -> None:
        if name := _owner(span):
            write_log(name, *_describe(span, "Started"))

    def on_span_end(self, span: Span) -> None:
        if name := _owner(span):
            write_log(name, *_describe(span, "Ended"))

    def force_flush(self) -> None:
        """Nothing is buffered."""

    def shutdown(self) -> None:
        """Nothing to close."""
