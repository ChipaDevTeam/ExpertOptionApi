"""Legacy indicator names backed by offline calculations; no broker actions occur here."""
from __future__ import annotations

from typing import Any, Optional

from signal_assistant.indicators import rsi, sma


def _extract_closes(data: Any) -> list[float]:
    if isinstance(data, (list, tuple)):
        values = []
        for item in data:
            values.append(float(item["close"] if isinstance(item, dict) else item))
        return values
    try:
        candles = data["message"]["candles"]
        values = []
        for candle in candles:
            for _, price_rows in candle.get("periods", []):
                for row in price_rows:
                    values.append(float(row[3]))
        return values
    except (KeyError, TypeError, IndexError, ValueError) as exc:
        raise ValueError("Expected a candle response or a sequence of close prices") from exc


class _AlligatorIndicator:
    """Compatibility helper that reports candidates and never places orders."""

    def __init__(self, candles: Any):
        self.prices = _extract_closes(candles)
        self.jaw = sma(self.prices, 13)
        self.teeth = sma(self.prices, 8)
        self.lips = sma(self.prices, 5)

    def extract_prices(self, candles: Any) -> list[float]:
        return _extract_closes(candles)

    def smoothed_moving_average(self, period: int, shift: int = 0):
        """Compatibility name; returns aligned SMA values, without shifting data."""
        if shift < 0:
            raise ValueError("shift must not be negative")
        return sma(self.prices, period)

    def evaluate_market(self, *_ignored, **_ignored_kw) -> str:
        if len(self.prices) < 13:
            return "WAIT"
        jaw, teeth, lips = self.jaw[-1], self.teeth[-1], self.lips[-1]
        if None in (jaw, teeth, lips):
            return "WAIT"
        if jaw > teeth > lips:
            return "CALL"
        if jaw < teeth < lips:
            return "PUT"
        return "WAIT"


def AlligatorIndicatorTest(candles: Any, *_ignored, **_ignored_kw) -> str:
    """Analyze caller-supplied candles locally; never connects or runs a polling loop."""
    return _AlligatorIndicator(candles).evaluate_market()


class _AssetAnalysis:
    def __init__(self, data: Any):
        self.closes = _extract_closes(data)
        self.data = self.closes

    def calculate_percentages(self):
        if len(self.closes) < 2:
            return []
        return [((current - previous) / previous * 100.0) if previous else 0.0 for previous, current in zip(self.closes, self.closes[1:])]

    def calculate_rsi(self, periods: int = 14) -> Optional[float]:
        values = rsi(self.closes, periods)
        return values[-1] if values else None

    def check_overbought_oversold(self, rsi_thresholds=(70, 30)):
        overbought, oversold = rsi_thresholds
        value = self.calculate_rsi()
        if value is None:
            return "Insufficient data"
        if value > overbought:
            return "Overbought"
        if value < oversold:
            return "Oversold"
        return "Neutral"


def extract_close_prices(data: Any) -> list[dict[str, float]]:
    return [{"close": value} for value in _extract_closes(data)]


def RelativeStrengthIndex(data: Any) -> dict[str, Any]:
    analysis = _AssetAnalysis(data)
    return {"RSI Value": analysis.calculate_rsi(), "Status": analysis.check_overbought_oversold()}
