"""Read-only public candle snapshots; never connects to broker accounts or places orders.

Coinbase Advanced Trade's public candle endpoint is used only for explicitly
selected Coinbase spot products. Its data is not an ExpertOption quote and must
not be treated as one without an independently validated asset mapping.
"""
from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from math import isfinite
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .indicators import Candle


PROVIDER_ID = "coinbase_advanced_trade_public"
BASE_URL = "https://api.coinbase.com/api/v3/brokerage/market/products"
TIMEFRAMES: dict[str, tuple[str, int]] = {
    "1m": ("ONE_MINUTE", 60),
    "5m": ("FIVE_MINUTE", 300),
    "15m": ("FIFTEEN_MINUTE", 900),
    "30m": ("THIRTY_MINUTE", 1800),
    "1h": ("ONE_HOUR", 3600),
    "2h": ("TWO_HOUR", 7200),
    "4h": ("FOUR_HOUR", 14400),
    "6h": ("SIX_HOUR", 21600),
    "1d": ("ONE_DAY", 86400),
}
_PRODUCT_ID = re.compile(r"^[A-Z0-9]+(?:-[A-Z0-9]+)+$")
_INTEGER_TIMESTAMP = re.compile(r"^[0-9]+$")


def _parse_timestamp(value: Any) -> int:
    if isinstance(value, bool):
        raise ValueError("Boolean timestamp")
    if isinstance(value, int):
        return value
    if isinstance(value, str) and _INTEGER_TIMESTAMP.fullmatch(value):
        return int(value)
    raise ValueError("Timestamp must be an integer or a digit-only string")


def _parse_price(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        raise ValueError("Price must be a number or numeric string")
    price = float(value)
    if not isfinite(price) or price <= 0:
        raise ValueError("Price must be finite and positive")
    return price


class FeedUnavailable(RuntimeError):
    """A public market-data request failed or returned invalid data."""


@dataclass(frozen=True)
class MarketSnapshot:
    provider: str
    product_id: str
    timeframe: str
    interval_seconds: int
    fetched_at: str
    candles: tuple[Candle, ...]
    fresh: bool
    complete: bool
    quality_notes: tuple[str, ...]

    @property
    def latest_closed_at(self) -> str | None:
        if not self.candles or self.candles[-1].timestamp is None:
            return None
        return datetime.fromtimestamp(
            self.candles[-1].timestamp + self.interval_seconds, tz=timezone.utc
        ).isoformat()

    def summary(self) -> dict[str, Any]:
        return {
            "provider": self.provider,
            "product_id": self.product_id,
            "timeframe": self.timeframe,
            "fetched_at": self.fetched_at,
            "latest_closed_at": self.latest_closed_at,
            "candle_count": len(self.candles),
            "fresh": self.fresh,
            "complete": self.complete,
            "quality_notes": list(self.quality_notes),
        }

    def to_dict(self) -> dict[str, Any]:
        result = self.summary()
        result["candles"] = [
            {
                "timestamp": candle.timestamp,
                "open": candle.open,
                "high": candle.high,
                "low": candle.low,
                "close": candle.close,
            }
            for candle in self.candles
        ]
        return result


class CoinbasePublicFeed:
    """Fetch closed public spot candles from Coinbase Advanced Trade.

    The endpoint is public and requires no API key. Poll conservatively: this
    adapter requests latest closed candles, not a tick-level WebSocket stream.
    """

    def __init__(
        self,
        product_id: str,
        timeframe: str = "1m",
        history: int = 90,
        timeout: float = 5.0,
        *,
        opener: Callable[..., Any] = urlopen,
        clock: Callable[[], float] = time.time,
    ) -> None:
        if not isinstance(product_id, str) or not _PRODUCT_ID.fullmatch(product_id):
            raise ValueError("product_id must be an explicit Coinbase-style pair such as BTC-USD")
        if timeframe not in TIMEFRAMES:
            raise ValueError(f"Unsupported timeframe: {timeframe}")
        if not isinstance(history, int) or isinstance(history, bool) or not 35 <= history <= 349:
            raise ValueError("history must be between 35 and 349 closed candles")
        if not isfinite(timeout) or timeout <= 0 or timeout > 30:
            raise ValueError("timeout must be finite and between 0 and 30 seconds")
        self.product_id = product_id
        self.timeframe = timeframe
        self.history = history
        self.timeout = timeout
        self._opener = opener
        self._clock = clock
        self.granularity, self.interval_seconds = TIMEFRAMES[timeframe]

    def fetch(self) -> MarketSnapshot:
        now = int(self._clock())
        start = max(0, now - (self.history + 1) * self.interval_seconds)
        query = urlencode(
            {
                "start": str(start),
                "end": str(now),
                "granularity": self.granularity,
                "limit": str(self.history + 1),
            }
        )
        url = f"{BASE_URL}/{self.product_id}/candles?{query}"
        request = Request(
            url,
            headers={
                "Accept": "application/json",
                "User-Agent": "EO2-Signal-Assistant/0.2 (read-only public market data)",
            },
            method="GET",
        )
        try:
            with self._opener(request, timeout=self.timeout) as response:
                status = getattr(response, "status", 200)
                if not 200 <= status < 300:
                    raise FeedUnavailable("Public market-data service returned a non-success status")
                raw = response.read(1_048_577)
        except FeedUnavailable:
            raise
        except (HTTPError, URLError, TimeoutError, OSError) as exc:
            raise FeedUnavailable("Public market-data service is temporarily unavailable") from exc

        if len(raw) > 1_048_576:
            raise FeedUnavailable("Public market-data response exceeded the size limit")
        try:
            payload = json.loads(raw)
        except (UnicodeDecodeError, json.JSONDecodeError, TypeError) as exc:
            raise FeedUnavailable("Public market-data response was not valid JSON") from exc
        if not isinstance(payload, dict) or not isinstance(payload.get("candles"), list):
            raise FeedUnavailable("Public market-data response did not contain candle data")
        if len(payload["candles"]) > 350:
            raise FeedUnavailable("Public market-data response exceeded the candle limit")

        closed: dict[int, Candle] = {}
        seen_timestamps: set[int] = set()
        for item in payload["candles"]:
            if not isinstance(item, dict):
                raise FeedUnavailable("Public market-data candle had an invalid shape")
            try:
                timestamp = _parse_timestamp(item["start"])
                open_price = _parse_price(item["open"])
                high = _parse_price(item["high"])
                low = _parse_price(item["low"])
                close = _parse_price(item["close"])
            except (KeyError, TypeError, ValueError, OverflowError) as exc:
                raise FeedUnavailable("Public market-data candle had invalid numeric fields") from exc
            prices = (open_price, high, low, close)
            if timestamp < 0 or timestamp % self.interval_seconds != 0:
                raise FeedUnavailable("Public market-data candle timestamp was negative or off-interval")
            if timestamp > now:
                raise FeedUnavailable("Public market-data candle timestamp was in the future")
            if not all(isfinite(value) and value > 0 for value in prices):
                raise FeedUnavailable("Public market-data candle had non-positive or non-finite values")
            if timestamp in seen_timestamps:
                raise FeedUnavailable("Public market-data response contained duplicate candles")
            seen_timestamps.add(timestamp)
            if timestamp + self.interval_seconds <= now:
                try:
                    closed[timestamp] = Candle(
                        open=open_price,
                        high=high,
                        low=low,
                        close=close,
                        timestamp=timestamp,
                    )
                except ValueError as exc:
                    raise FeedUnavailable("Public market-data candle OHLC values were inconsistent") from exc

        candles = tuple(closed[key] for key in sorted(closed)[-self.history :])
        if not candles:
            raise FeedUnavailable("No completed candles were returned for this product and timeframe")

        expected = self.history
        complete = len(candles) == expected and all(
            right.timestamp - left.timestamp == self.interval_seconds
            for left, right in zip(candles, candles[1:])
        )
        latest_end = candles[-1].timestamp + self.interval_seconds  # type: ignore[operator]
        age_seconds = max(0, now - latest_end)
        fresh = age_seconds <= 2 * self.interval_seconds

        notes = ["Coinbase public spot data; it is not an ExpertOption quote."]
        if not complete:
            notes.append("Candle history is incomplete or has gaps; no candles were interpolated.")
        if not fresh:
            notes.append("Latest completed candle is stale for the selected timeframe.")
        fetched_at = datetime.fromtimestamp(now, tz=timezone.utc).isoformat()
        return MarketSnapshot(
            provider=PROVIDER_ID,
            product_id=self.product_id,
            timeframe=self.timeframe,
            interval_seconds=self.interval_seconds,
            fetched_at=fetched_at,
            candles=candles,
            fresh=fresh,
            complete=complete,
            quality_notes=tuple(notes),
        )
