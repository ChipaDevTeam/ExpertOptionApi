"""Conservative signal-only decision gate; never imports or calls broker code."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from math import isfinite
from typing import Optional, Sequence

from .indicators import Candle, atr, ema, macd, rsi, trend


@dataclass(frozen=True)
class Observation:
    closes: tuple[float, ...]
    observed_at: str
    asset_name: Optional[str] = None
    timeframe: Optional[str] = None
    chart_readable: bool = False
    data_fresh: bool = False
    source: str = "unknown"
    quality_notes: tuple[str, ...] = ()
    candles: tuple[Candle, ...] = ()

    def __post_init__(self) -> None:
        try:
            timestamp = datetime.fromisoformat(self.observed_at.replace("Z", "+00:00"))
        except (ValueError, TypeError) as exc:
            raise ValueError("observed_at must be an ISO-8601 timestamp") from exc
        if timestamp.tzinfo is None:
            raise ValueError("observed_at must include a timezone")


@dataclass(frozen=True)
class Signal:
    direction: str
    asset_name: Optional[str]
    timeframe: Optional[str]
    timestamp: str
    confidence_score: Optional[float]
    supporting_indicators: tuple[str, ...]
    trend_direction: str
    market_condition: str
    risk_level: str
    explanation: str
    review_condition: str
    quality_notes: tuple[str, ...]

    def to_dict(self) -> dict:
        result = asdict(self)
        result["supporting_indicators"] = list(self.supporting_indicators)
        result["quality_notes"] = list(self.quality_notes)
        return result


class SignalEngine:
    """Calculate candidate signals from validated values; never place orders."""

    def __init__(self, min_history: int = 35, max_atr_fraction: float = 0.03) -> None:
        if not isinstance(min_history, int) or isinstance(min_history, bool) or min_history < 26:
            raise ValueError("min_history must be at least 26")
        if isinstance(max_atr_fraction, bool) or not isinstance(max_atr_fraction, (int, float)):
            raise ValueError("max_atr_fraction must be a positive finite number")
        try:
            max_atr_fraction = float(max_atr_fraction)
        except (OverflowError, ValueError) as exc:
            raise ValueError("max_atr_fraction must be a positive finite number") from exc
        if not isfinite(max_atr_fraction) or max_atr_fraction <= 0:
            raise ValueError("max_atr_fraction must be a positive finite number")
        self.min_history = min_history
        self.max_atr_fraction = max_atr_fraction

    def analyze(self, observation: Observation) -> Signal:
        base = dict(
            asset_name=observation.asset_name,
            timeframe=observation.timeframe,
            timestamp=observation.observed_at,
            confidence_score=None,
            supporting_indicators=(),
            trend_direction="UNKNOWN",
            market_condition="UNKNOWN",
            risk_level="UNKNOWN",
            review_condition="Re-evaluate only after a new, complete and validated chart observation.",
            quality_notes=observation.quality_notes,
        )
        if not observation.chart_readable:
            return Signal(direction="WAIT", explanation="The chart was not validated as readable.", **base)
        if not observation.data_fresh:
            return Signal(direction="WAIT", explanation="The observation is not confirmed as fresh.", **base)
        if not observation.asset_name or not observation.timeframe:
            return Signal(direction="WAIT", explanation="Asset name or timeframe is missing.", **base)
        if len(observation.closes) < self.min_history:
            return Signal(direction="WAIT", explanation="There is not enough validated price history.", **base)
        try:
            if any(isinstance(value, bool) for value in observation.closes):
                return Signal(direction="WAIT", explanation="Price history contains invalid Boolean values.", **base)
            values = tuple(float(value) for value in observation.closes)
        except (TypeError, ValueError, OverflowError):
            return Signal(direction="WAIT", explanation="Price history contains invalid values.", **base)
        if any(not isfinite(value) or value <= 0 for value in values):
            return Signal(direction="WAIT", explanation="Price history contains invalid or non-positive values.", **base)

        try:
            current_trend = trend(values)
            rsi_values = rsi(values, 14)
            macd_line, macd_signal, macd_hist = macd(values)
        except (TypeError, ValueError, OverflowError):
            return Signal(direction="WAIT", explanation="Indicator arithmetic is invalid or overflowed.", **base)
        latest_rsi = rsi_values[-1]
        latest_hist = macd_hist[-1]
        latest_macd = macd_line[-1]
        latest_signal = macd_signal[-1]
        if None in (latest_rsi, latest_hist, latest_macd, latest_signal):
            return Signal(direction="WAIT", trend_direction=current_trend, explanation="Indicator warm-up is incomplete.", **{k:v for k,v in base.items() if k != "trend_direction"})

        votes: dict[str, list[str]] = {"CALL": [], "PUT": []}
        if current_trend == "UP":
            votes["CALL"].append("EMA trend")
        elif current_trend == "DOWN":
            votes["PUT"].append("EMA trend")
        if latest_rsi <= 30:
            votes["CALL"].append("RSI oversold zone")
        elif latest_rsi >= 70:
            votes["PUT"].append("RSI overbought zone")
        if latest_macd > latest_signal and latest_hist > 0:
            votes["CALL"].append("MACD momentum")
        elif latest_macd < latest_signal and latest_hist < 0:
            votes["PUT"].append("MACD momentum")

        if len(observation.candles) < 14:
            return Signal(direction="WAIT", trend_direction=current_trend, explanation="Measured volatility context is missing or too short.", **{k:v for k,v in base.items() if k != "trend_direction"})
        if abs(observation.candles[-1].close - values[-1]) > max(1e-8, abs(values[-1]) * 1e-5):
            return Signal(direction="WAIT", trend_direction=current_trend, explanation="Candle and close-series observations do not match.", **{k:v for k,v in base.items() if k != "trend_direction"})
        try:
            volatility = atr(observation.candles, 14)[-1]
        except (TypeError, ValueError, OverflowError):
            return Signal(direction="WAIT", trend_direction=current_trend, explanation="ATR risk measurement is invalid or overflowed.", **{k:v for k,v in base.items() if k != "trend_direction"})
        if volatility is None or not isfinite(volatility):
            return Signal(direction="WAIT", trend_direction=current_trend, explanation="ATR risk measurement is unavailable.", **{k:v for k,v in base.items() if k != "trend_direction"})
        fraction = volatility / values[-1]
        if not isfinite(fraction):
            return Signal(direction="WAIT", trend_direction=current_trend, explanation="ATR risk fraction is non-finite.", **{k:v for k,v in base.items() if k != "trend_direction"})
        risk = "HIGH" if fraction >= self.max_atr_fraction else "NORMAL"
        if risk == "HIGH":
            return Signal(direction="WAIT", trend_direction=current_trend, market_condition="HIGH_VOLATILITY", risk_level=risk, explanation="Measured ATR exceeds the configured risk threshold.", **{k:v for k,v in base.items() if k not in ("trend_direction", "market_condition", "risk_level")})

        call_count, put_count = len(votes["CALL"]), len(votes["PUT"])
        if call_count >= 2 and put_count == 0:
            direction, evidence = "CALL", tuple(votes["CALL"])
        elif put_count >= 2 and call_count == 0:
            direction, evidence = "PUT", tuple(votes["PUT"])
        else:
            reason = "Indicators conflict." if call_count and put_count else "Fewer than two technical checks agree."
            return Signal(direction="WAIT", trend_direction=current_trend, market_condition="MIXED_OR_INSUFFICIENT", risk_level=risk, explanation=reason, **{k:v for k,v in base.items() if k not in ("trend_direction", "market_condition", "risk_level")})

        return Signal(
            direction=direction,
            trend_direction=current_trend,
            market_condition="TRENDING",
            risk_level=risk,
            supporting_indicators=evidence,
            explanation="A technical candidate passed the configured agreement checks. This is not a prediction guarantee or an instruction to trade.",
            **{k:v for k,v in base.items() if k not in ("trend_direction", "market_condition", "risk_level", "supporting_indicators")},
        )


def signal_from_closes(closes: Sequence[float], *, asset_name: Optional[str] = None, timeframe: Optional[str] = None, observed_at: Optional[str] = None, chart_readable: bool = False, data_fresh: bool = False) -> Signal:
    """Convenience API for offline analysis; timestamps must remain explicit/testable."""
    timestamp = observed_at or datetime.now(timezone.utc).isoformat()
    return SignalEngine().analyze(Observation(tuple(closes), timestamp, asset_name, timeframe, chart_readable, data_fresh))
