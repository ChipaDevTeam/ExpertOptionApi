"""Backend-only Twelve Data tick ingestion and strict 30-second OHLC aggregation.

This module provides reference FX data only. It does not connect to ExpertOption,
read Android screenshots, emit directional signals, or place trades. No missing
bars are synthesized; the stream must be warmed up before it is usable.
"""
from __future__ import annotations

import json
import os
import time
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from math import floor, isfinite
from typing import Any, AsyncIterator, Callable

from .indicators import Candle
from .market_feed import MarketSnapshot

PROVIDER_ID = "twelve_data_realtime_tick"
WEBSOCKET_URL = "wss://ws.twelvedata.com/v1/quotes/price"
DEFAULT_SYMBOL = "EUR/USD"
BAR_SECONDS = 30
MAX_EVENT_BYTES = 16_384


class TickFeedUnavailable(RuntimeError):
    """The upstream tick stream or its event data is unavailable or invalid."""


def _number(value: Any, field: str, *, positive: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise ValueError(f"{field} must be a finite number")
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{field} must be a finite number") from exc
    if not isfinite(result) or (positive and result <= 0):
        raise ValueError(f"{field} must be finite" + (" and positive" if positive else ""))
    return result


@dataclass(frozen=True)
class FXTick:
    symbol: str
    timestamp: float
    price: float
    bid: float | None = None
    ask: float | None = None


def parse_twelve_data_event(raw: str | bytes | dict[str, Any], expected_symbol: str = DEFAULT_SYMBOL) -> FXTick | None:
    """Parse one Twelve Data event; return None for valid status events.

    Raw network event bodies are size-limited and never included in exceptions.
    The key is sent separately in the WebSocket header and is not parsed here.
    """
    if not isinstance(expected_symbol, str) or not expected_symbol.strip():
        raise ValueError("expected_symbol is required")
    if isinstance(raw, bytes):
        if len(raw) > MAX_EVENT_BYTES:
            raise TickFeedUnavailable("Market-data event exceeded the size limit")
        try:
            raw = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise TickFeedUnavailable("Market-data event was not valid UTF-8") from exc
    if isinstance(raw, str):
        if len(raw.encode("utf-8")) > MAX_EVENT_BYTES:
            raise TickFeedUnavailable("Market-data event exceeded the size limit")
        try:
            event = json.loads(raw)
        except (json.JSONDecodeError, TypeError) as exc:
            raise TickFeedUnavailable("Market-data event was not valid JSON") from exc
    else:
        event = raw
    if not isinstance(event, dict):
        raise TickFeedUnavailable("Market-data event had an invalid shape")

    event_type = event.get("event")
    if not isinstance(event_type, str):
        raise TickFeedUnavailable("Market-data event type was not recognized")
    if event_type in {"status", "subscribe-status"}:
        status = event.get("status")
        if status is not None and not isinstance(status, str):
            raise TickFeedUnavailable("Market-data status event had an invalid shape")
        if status in {"error", "failed", "fail"} or event.get("fails"):
            raise TickFeedUnavailable("Market-data subscription was rejected")
        if event_type == "subscribe-status" and event.get("status") != "ok":
            raise TickFeedUnavailable("Market-data subscription was not confirmed")
        return None
    if event_type == "heartbeat":
        return None
    if event_type != "price":
        raise TickFeedUnavailable("Market-data event type was not recognized")

    symbol = event.get("symbol")
    if not isinstance(symbol, str) or symbol.strip().upper() != expected_symbol.strip().upper():
        raise TickFeedUnavailable("Market-data event symbol did not match the requested instrument")
    try:
        timestamp = _number(event.get("timestamp"), "timestamp")
        price = _number(event.get("price"), "price", positive=True)
        bid = _number(event["bid"], "bid", positive=True) if event.get("bid") is not None else None
        ask = _number(event["ask"], "ask", positive=True) if event.get("ask") is not None else None
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        raise TickFeedUnavailable("Market-data event contained invalid numeric fields") from exc
    if timestamp <= 0 or timestamp >= 100_000_000_000:
        raise TickFeedUnavailable("Market-data timestamp was outside the supported Unix-seconds range")
    if (bid is None) != (ask is None):
        raise TickFeedUnavailable("Market-data event contained only one side of the bid/ask quote")
    if bid is not None and ask is not None and bid > ask:
        raise TickFeedUnavailable("Market-data bid exceeded ask")
    return FXTick(symbol=expected_symbol.strip().upper(), timestamp=timestamp, price=price, bid=bid, ask=ask)


class TwelveDataWebSocketFeed:
    """Subscribe to read-only Twelve Data price ticks with a server-side key.

    Provide ``TWELVE_DATA_API_KEY`` only in the backend runtime environment.
    WebSocket access and the requested symbol depend on the provider's current
    subscription entitlement. This class does not retry or conceal feed errors.
    """

    def __init__(
        self,
        api_key: str | None = None,
        symbol: str = DEFAULT_SYMBOL,
        *,
        connection_factory: Callable[..., Any] | None = None,
        connect_timeout: float = 10.0,
    ) -> None:
        key = api_key if api_key is not None else os.getenv("TWELVE_DATA_API_KEY")
        if not isinstance(key, str) or not key.strip():
            raise TickFeedUnavailable("Set TWELVE_DATA_API_KEY in the protected backend runtime")
        if not isinstance(symbol, str) or len(symbol) != 7 or symbol[3] != "/" or not symbol[:3].isalpha() or not symbol[4:].isalpha():
            raise ValueError("symbol must be a non-OTC currency pair such as EUR/USD")
        if isinstance(connect_timeout, bool) or not isinstance(connect_timeout, (int, float)) or not isfinite(connect_timeout) or connect_timeout <= 0 or connect_timeout > 60:
            raise ValueError("connect_timeout must be a finite number between 0 and 60 seconds")
        self._api_key = key.strip()
        self.symbol = symbol.upper()
        self._connection_factory = connection_factory
        self.connect_timeout = float(connect_timeout)

    async def ticks(self) -> AsyncIterator[FXTick]:
        """Yield validated ticks until the upstream closes or raises an error."""
        connector = self._connection_factory
        if connector is None:
            try:
                from websockets.asyncio.client import connect
            except ImportError as exc:
                raise TickFeedUnavailable("Install the optional live-market-data dependency") from exc
            connector = connect

        # Keep the credential out of the URL, subscription body, and application logs.
        async with connector(
            WEBSOCKET_URL,
            additional_headers={"X-TD-APIKEY": self._api_key},
            open_timeout=self.connect_timeout,
            ping_interval=20,
            ping_timeout=20,
            max_size=MAX_EVENT_BYTES,
        ) as websocket:
            subscription = {
                "action": "subscribe",
                "params": {"symbols": [{"symbol": self.symbol, "type": "Forex"}]},
            }
            await websocket.send(json.dumps(subscription, separators=(",", ":")))
            async for raw in websocket:
                tick = parse_twelve_data_event(raw, self.symbol)
                if tick is not None:
                    yield tick


class ThirtySecondBarAggregator:
    """Build observed 30-second bars without interpolation or persistence."""

    def __init__(
        self,
        symbol: str = DEFAULT_SYMBOL,
        *,
        history: int = 180,
        min_history: int = 35,
        max_tick_age_seconds: float = 5.0,
        clock: Callable[[], float] = time.time,
    ) -> None:
        if not isinstance(symbol, str) or len(symbol) != 7 or symbol[3] != "/" or not symbol[:3].isalpha() or not symbol[4:].isalpha():
            raise ValueError("symbol must be a non-OTC currency pair such as EUR/USD")
        if not isinstance(history, int) or isinstance(history, bool) or history < 1:
            raise ValueError("history must be a positive integer")
        if not isinstance(min_history, int) or isinstance(min_history, bool) or min_history < 1 or min_history > history:
            raise ValueError("min_history must be between 1 and history")
        if isinstance(max_tick_age_seconds, bool) or not isinstance(max_tick_age_seconds, (int, float)) or not isfinite(max_tick_age_seconds) or max_tick_age_seconds <= 0 or max_tick_age_seconds > 30:
            raise ValueError("max_tick_age_seconds must be positive and at most one bar")
        self.symbol = symbol.upper()
        self.history = history
        self.min_history = min_history
        self.max_tick_age_seconds = float(max_tick_age_seconds)
        self._clock = clock
        self._bars: deque[Candle] = deque(maxlen=history)
        self._bar_start: int | None = None
        self._open: float | None = None
        self._high: float | None = None
        self._low: float | None = None
        self._close: float | None = None
        self._last_tick_time: float | None = None

    def add(self, tick: FXTick, *, now: float | None = None) -> None:
        """Add one fresh tick; gaps are preserved and out-of-order ticks rejected."""
        current_time = float(self._clock() if now is None else now)
        if not isfinite(current_time):
            raise ValueError("now must be a finite Unix timestamp")
        if not isinstance(tick, FXTick) or tick.symbol.upper() != self.symbol:
            raise TickFeedUnavailable("Market-data tick symbol did not match the aggregator")
        try:
            event_time = _number(tick.timestamp, "timestamp")
            price = _number(tick.price, "price", positive=True)
        except (TypeError, ValueError, OverflowError) as exc:
            raise TickFeedUnavailable("Market-data tick contained invalid values") from exc
        age = current_time - event_time
        if age < -1.0:
            raise TickFeedUnavailable("Market-data tick timestamp is in the future")
        if age > self.max_tick_age_seconds:
            raise TickFeedUnavailable("Market-data tick is stale for a 30-second analysis")
        if self._last_tick_time is not None and event_time < self._last_tick_time:
            raise TickFeedUnavailable("Out-of-order market-data tick was rejected")

        bar_start = int(floor(event_time / BAR_SECONDS) * BAR_SECONDS)
        if self._bar_start is None:
            self._start_bar(bar_start, price)
        elif bar_start < self._bar_start:
            raise TickFeedUnavailable("Late tick arrived after its 30-second bar was closed")
        elif bar_start == self._bar_start:
            self._high = max(self._high, price)  # type: ignore[arg-type]
            self._low = min(self._low, price)  # type: ignore[arg-type]
            self._close = price
        else:
            self._finish_bar()
            self._start_bar(bar_start, price)
        self._last_tick_time = event_time

    def _start_bar(self, start: int, price: float) -> None:
        self._bar_start = start
        self._open = self._high = self._low = self._close = price

    def _finish_bar(self) -> None:
        assert self._bar_start is not None
        assert self._open is not None and self._high is not None
        assert self._low is not None and self._close is not None
        self._bars.append(
            Candle(open=self._open, high=self._high, low=self._low, close=self._close, timestamp=self._bar_start)
        )

    def snapshot(self, *, now: float | None = None) -> MarketSnapshot:
        """Return observed closed bars plus freshness/completeness gates."""
        current_time = float(self._clock() if now is None else now)
        if not isfinite(current_time):
            raise ValueError("now must be a finite Unix timestamp")
        candles = tuple(self._bars)
        age = None if self._last_tick_time is None else current_time - self._last_tick_time
        fresh = age is not None and -1.0 <= age <= self.max_tick_age_seconds
        recent = candles[-self.min_history :]
        has_gaps = any(
            left.timestamp is not None
            and right.timestamp is not None
            and right.timestamp - left.timestamp != BAR_SECONDS
            for left, right in zip(recent, recent[1:])
        )
        complete = len(recent) == self.min_history and not has_gaps
        notes = ["Twelve Data EUR/USD reference ticks; this is not an ExpertOption venue quote."]
        if len(candles) < self.min_history:
            notes.append("30-second history is warming up; no missing bars have been fabricated.")
        if has_gaps:
            notes.append("30-second history has gaps; directional analysis must remain WAIT.")
        if not fresh:
            notes.append("The latest reference tick is stale or unavailable.")
        fetched_at = datetime.fromtimestamp(current_time, tz=timezone.utc).isoformat()
        return MarketSnapshot(
            provider=PROVIDER_ID,
            product_id=self.symbol,
            timeframe="30s",
            interval_seconds=BAR_SECONDS,
            fetched_at=fetched_at,
            candles=candles,
            fresh=fresh,
            complete=complete,
            quality_notes=tuple(notes),
        )
