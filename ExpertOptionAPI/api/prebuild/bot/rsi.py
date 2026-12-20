"""Offline RSI helper; intentionally contains no broker client or order methods."""

from __future__ import annotations

from typing import Optional, Sequence

from signal_assistant.indicators import rsi


class RSI:
    def __init__(self, closes: Sequence[float] = ()) -> None:
        self.closes = tuple(float(value) for value in closes)

    def calculate(self, closes: Optional[Sequence[float]] = None, period: int = 14) -> Optional[float]:
        data = self.closes if closes is None else tuple(float(value) for value in closes)
        values = rsi(data, period)
        return values[-1] if values else None


class Statistics:
    def __init__(self, period: int = 14) -> None:
        if period < 1:
            raise ValueError("period must be positive")
        self.period = period

    def _CalculateRSI(self, closes: Sequence[float]) -> Optional[float]:
        return RSI(closes).calculate(period=self.period)


__all__ = ["RSI", "Statistics"]
