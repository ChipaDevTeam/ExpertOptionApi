import unittest

from signal_assistant.indicators import (
    Candle,
    adx,
    candlestick_pattern,
    macd,
    multi_timeframe_trend,
    price_action_trend,
    stochastic,
    support_resistance,
    trend,
)


class IndicatorCoverageTests(unittest.TestCase):
    def test_macd_outputs_aligned_lines_after_warmup(self):
        values = tuple(float(i) for i in range(80))
        line, signal, histogram = macd(values, fast=3, slow=5, signal=2)
        self.assertEqual(len(line), len(values))
        self.assertIsNone(line[3])
        self.assertIsNotNone(line[-1])
        self.assertIsNotNone(signal[-1])
        self.assertIsNotNone(histogram[-1])

    def test_stochastic_flat_range_is_neutral(self):
        candles = tuple(Candle(5, 5, 5, 5) for _ in range(6))
        k, d = stochastic(candles, period=3, smooth=2)
        self.assertEqual(k[-1], 50.0)
        self.assertEqual(d[-1], 50.0)

    def test_adx_warmup_and_flat_series(self):
        candles = tuple(Candle(10, 11, 9, 10) for _ in range(6))
        values = adx(candles, period=3)
        self.assertTrue(all(value is None for value in values[:-1]))
        self.assertEqual(values[-1], 0.0)

    def test_support_resistance_uses_latest_window(self):
        self.assertEqual(support_resistance([8, 2, 5, 3], lookback=3), (2.0, 5.0))
        self.assertEqual(support_resistance([1, 2], lookback=3), (None, None))

    def test_trend_uses_initialized_ema_values(self):
        self.assertEqual(trend(list(range(40)), fast=3, slow=8), "UP")
        self.assertEqual(trend(list(range(40, 0, -1)), fast=3, slow=8), "DOWN")

    def test_doji_and_engulfing_patterns(self):
        doji = Candle(10, 11, 9, 10.05)
        self.assertEqual(candlestick_pattern([doji]), "doji")
        bearish = Candle(10, 10.5, 7.5, 8)
        bullish = Candle(7.8, 10.5, 7.5, 10.2)
        self.assertEqual(candlestick_pattern([bearish, bullish]), "bullish_engulfing")

    def test_multi_timeframe_agreement_and_conflict(self):
        rising = tuple(float(i) for i in range(40))
        falling = tuple(float(40 - i) for i in range(40))
        self.assertEqual(multi_timeframe_trend({"1m": rising, "5m": rising}, 3, 8), "ALIGNED_UP")
        self.assertEqual(multi_timeframe_trend({"1m": rising, "5m": falling}, 3, 8), "CONFLICTING")
        self.assertEqual(multi_timeframe_trend({}, 3, 8), "INSUFFICIENT")

    def test_price_action_requires_consistent_swing_structure(self):
        rising = [
            Candle(1, 2, 0.5, 1.5),
            Candle(1.5, 3, 1, 2.5),
            Candle(2.5, 4, 2, 3.5),
        ]
        self.assertEqual(price_action_trend(rising), "UP")
        self.assertEqual(price_action_trend(rising[:2]), "INSUFFICIENT")


if __name__ == "__main__":
    unittest.main()
