"""Deterministic indicators for validated OHLC data; no network or execution side effects."""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite, sqrt
from statistics import mean
from typing import Iterable, Optional, Sequence

Number = Optional[float]


@dataclass(frozen=True)
class Candle:
    open: float
    high: float
    low: float
    close: float
    timestamp: Optional[int] = None

    def __post_init__(self) -> None:
        values = (self.open, self.high, self.low, self.close)
        if not all(isfinite(float(value)) for value in values):
            raise ValueError("Candle prices must be finite numbers")
        if self.high < self.low or self.high < max(self.open, self.close) or self.low > min(self.open, self.close):
            raise ValueError("Candle OHLC values are inconsistent")


def _period(period: int) -> int:
    if not isinstance(period, int) or period < 1:
        raise ValueError("period must be a positive integer")
    return period


def _finite_values(values: Iterable[float]) -> list[float]:
    result = [float(value) for value in values]
    if not all(isfinite(value) for value in result):
        raise ValueError("Input values must be finite numbers")
    return result


def sma(values: Sequence[float], period: int) -> tuple[Number, ...]:
    """Simple moving average aligned to input; warm-up positions are None."""
    period = _period(period)
    data = _finite_values(values)
    out: list[Number] = [None] * len(data)
    for end in range(period - 1, len(data)):
        out[end] = mean(data[end - period + 1 : end + 1])
    return tuple(out)


def ema(values: Sequence[float], period: int) -> tuple[Number, ...]:
    """EMA seeded by the first period's SMA and aligned to input."""
    period = _period(period)
    data = _finite_values(values)
    out: list[Number] = [None] * len(data)
    if len(data) < period:
        return tuple(out)
    current = mean(data[:period])
    out[period - 1] = current
    alpha = 2.0 / (period + 1.0)
    for index in range(period, len(data)):
        current = alpha * data[index] + (1.0 - alpha) * current
        out[index] = current
    return tuple(out)


def rsi(values: Sequence[float], period: int = 14) -> tuple[Number, ...]:
    """Wilder RSI; flat windows return 50, gain-only 100, loss-only 0."""
    period = _period(period)
    data = _finite_values(values)
    out: list[Number] = [None] * len(data)
    if len(data) <= period:
        return tuple(out)
    deltas = [data[i] - data[i - 1] for i in range(1, len(data))]
    avg_gain = sum(max(delta, 0.0) for delta in deltas[:period]) / period
    avg_loss = sum(max(-delta, 0.0) for delta in deltas[:period]) / period

    def value(gain: float, loss: float) -> float:
        if gain == 0.0 and loss == 0.0:
            return 50.0
        if loss == 0.0:
            return 100.0
        if gain == 0.0:
            return 0.0
        rs = gain / loss
        return 100.0 - 100.0 / (1.0 + rs)

    out[period] = value(avg_gain, avg_loss)
    for index in range(period + 1, len(data)):
        delta = data[index] - data[index - 1]
        avg_gain = (avg_gain * (period - 1) + max(delta, 0.0)) / period
        avg_loss = (avg_loss * (period - 1) + max(-delta, 0.0)) / period
        out[index] = value(avg_gain, avg_loss)
    return tuple(out)


def macd(values: Sequence[float], fast: int = 12, slow: int = 26, signal: int = 9):
    """Return MACD, signal, and histogram series, each aligned to input."""
    if fast >= slow:
        raise ValueError("fast period must be less than slow period")
    data = _finite_values(values)
    fast_line, slow_line = ema(data, fast), ema(data, slow)
    line: list[Number] = [None] * len(data)
    compact: list[float] = []
    compact_indices: list[int] = []
    for index, (a, b) in enumerate(zip(fast_line, slow_line)):
        if a is not None and b is not None:
            line[index] = a - b
            compact.append(a - b)
            compact_indices.append(index)
    compact_signal = ema(compact, signal)
    signal_line: list[Number] = [None] * len(data)
    histogram: list[Number] = [None] * len(data)
    for compact_index, source_index in enumerate(compact_indices):
        signal_value = compact_signal[compact_index]
        signal_line[source_index] = signal_value
        if signal_value is not None and line[source_index] is not None:
            histogram[source_index] = line[source_index] - signal_value
    return tuple(line), tuple(signal_line), tuple(histogram)


def bollinger(values: Sequence[float], period: int = 20, deviations: float = 2.0):
    """Return upper, middle, lower bands using population standard deviation."""
    period = _period(period)
    if deviations <= 0 or not isfinite(deviations):
        raise ValueError("deviations must be a positive finite number")
    data = _finite_values(values)
    middle = sma(data, period)
    upper: list[Number] = [None] * len(data)
    lower: list[Number] = [None] * len(data)
    for index in range(period - 1, len(data)):
        window = data[index - period + 1 : index + 1]
        avg = middle[index]
        assert avg is not None
        variance = sum((item - avg) ** 2 for item in window) / period
        width = deviations * sqrt(variance)
        upper[index], lower[index] = avg + width, avg - width
    return tuple(upper), middle, tuple(lower)


def stochastic(candles: Sequence[Candle], period: int = 14, smooth: int = 3):
    """Return %K and %D lines aligned to candles; flat ranges produce 50."""
    period, smooth = _period(period), _period(smooth)
    data = list(candles)
    k: list[Number] = [None] * len(data)
    for index in range(period - 1, len(data)):
        window = data[index - period + 1 : index + 1]
        highest = max(c.high for c in window)
        lowest = min(c.low for c in window)
        k[index] = 50.0 if highest == lowest else 100.0 * (data[index].close - lowest) / (highest - lowest)
    d: list[Number] = [None] * len(data)
    for index in range(len(data)):
        start = index - smooth + 1
        if start >= 0 and all(value is not None for value in k[start : index + 1]):
            d[index] = mean(value for value in k[start : index + 1] if value is not None)
    return tuple(k), tuple(d)


def atr(candles: Sequence[Candle], period: int = 14) -> tuple[Number, ...]:
    """Wilder average true range aligned to candles."""
    period = _period(period)
    data = list(candles)
    out: list[Number] = [None] * len(data)
    if len(data) < period:
        return tuple(out)
    true_ranges = []
    for index, candle in enumerate(data):
        previous_close = data[index - 1].close if index else candle.close
        true_ranges.append(max(candle.high - candle.low, abs(candle.high - previous_close), abs(candle.low - previous_close)))
    current = mean(true_ranges[:period])
    out[period - 1] = current
    for index in range(period, len(data)):
        current = (current * (period - 1) + true_ranges[index]) / period
        out[index] = current
    return tuple(out)


def adx(candles: Sequence[Candle], period: int = 14) -> tuple[Number, ...]:
    """Wilder ADX with aligned warm-up values. Requires at least 2*period candles."""
    period = _period(period)
    data = list(candles)
    out: list[Number] = [None] * len(data)
    if len(data) < 2 * period:
        return tuple(out)
    trs: list[float] = []
    plus_dm: list[float] = []
    minus_dm: list[float] = []
    for index, candle in enumerate(data):
        prev = data[index - 1] if index else candle
        up = candle.high - prev.high
        down = prev.low - candle.low
        plus_dm.append(up if up > down and up > 0 else 0.0)
        minus_dm.append(down if down > up and down > 0 else 0.0)
        trs.append(max(candle.high - candle.low, abs(candle.high - prev.close), abs(candle.low - prev.close)))
    smooth_tr = sum(trs[1 : period + 1])
    smooth_plus = sum(plus_dm[1 : period + 1])
    smooth_minus = sum(minus_dm[1 : period + 1])
    dx_values: list[tuple[int, float]] = []
    for index in range(period, len(data)):
        if index > period:
            smooth_tr = smooth_tr - smooth_tr / period + trs[index]
            smooth_plus = smooth_plus - smooth_plus / period + plus_dm[index]
            smooth_minus = smooth_minus - smooth_minus / period + minus_dm[index]
        plus_di = 0.0 if smooth_tr == 0 else 100.0 * smooth_plus / smooth_tr
        minus_di = 0.0 if smooth_tr == 0 else 100.0 * smooth_minus / smooth_tr
        denom = plus_di + minus_di
        dx = 0.0 if denom == 0 else 100.0 * abs(plus_di - minus_di) / denom
        dx_values.append((index, dx))
    if len(dx_values) < period:
        return tuple(out)
    current = mean(value for _, value in dx_values[:period])
    start_index = dx_values[period - 1][0]
    out[start_index] = current
    for index, dx in dx_values[period:]:
        current = (current * (period - 1) + dx) / period
        out[index] = current
    return tuple(out)


def trend(values: Sequence[float], fast: int = 12, slow: int = 26) -> str:
    """Return UP, DOWN, or NEUTRAL using the latest fully initialized EMAs."""
    if fast >= slow:
        raise ValueError("fast period must be less than slow period")
    fast_line, slow_line = ema(values, fast), ema(values, slow)
    pairs = [(a, b) for a, b in zip(fast_line, slow_line) if a is not None and b is not None]
    if not pairs:
        return "NEUTRAL"
    a, b = pairs[-1]
    return "UP" if a > b else "DOWN" if a < b else "NEUTRAL"


def support_resistance(values: Sequence[float], lookback: int = 20) -> tuple[Number, Number]:
    """Return rolling support and resistance from the latest lookback values."""
    lookback = _period(lookback)
    data = _finite_values(values)
    if len(data) < lookback:
        return None, None
    window = data[-lookback:]
    return min(window), max(window)


def candlestick_pattern(candles: Sequence[Candle]) -> Optional[str]:
    """Recognize only simple, deterministic doji and engulfing patterns."""
    data = list(candles)
    if not data:
        return None
    current = data[-1]
    span = current.high - current.low
    if span == 0 or abs(current.close - current.open) <= span * 0.1:
        return "doji"
    if len(data) < 2:
        return None
    previous = data[-2]
    previous_bearish = previous.close < previous.open
    previous_bullish = previous.close > previous.open
    current_bullish = current.close > current.open
    current_bearish = current.close < current.open
    if previous_bearish and current_bullish and current.open <= previous.close and current.close >= previous.open:
        return "bullish_engulfing"
    if previous_bullish and current_bearish and current.open >= previous.close and current.close <= previous.open:
        return "bearish_engulfing"
    return None


def multi_timeframe_trend(series_by_timeframe: dict[str, Sequence[float]], fast: int = 12, slow: int = 26) -> str:
    """Summarize EMA direction agreement; missing/neutral series remain insufficient."""
    if not series_by_timeframe:
        return "INSUFFICIENT"
    directions = [trend(values, fast=fast, slow=slow) for values in series_by_timeframe.values()]
    if any(direction == "NEUTRAL" for direction in directions):
        return "INSUFFICIENT"
    if all(direction == "UP" for direction in directions):
        return "ALIGNED_UP"
    if all(direction == "DOWN" for direction in directions):
        return "ALIGNED_DOWN"
    return "CONFLICTING"


def price_action_trend(candles: Sequence[Candle]) -> str:
    """Classify three-candle swing structure as UP, DOWN, MIXED, or INSUFFICIENT."""
    if len(candles) < 3:
        return "INSUFFICIENT"
    first, second, third = candles[-3:]
    higher_highs = first.high < second.high < third.high
    higher_lows = first.low < second.low < third.low
    lower_highs = first.high > second.high > third.high
    lower_lows = first.low > second.low > third.low
    if higher_highs and higher_lows:
        return "UP"
    if lower_highs and lower_lows:
        return "DOWN"
    return "MIXED"
