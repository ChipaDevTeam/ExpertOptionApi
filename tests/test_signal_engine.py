import math
import unittest

from signal_assistant.engine import Observation, SignalEngine
from signal_assistant.indicators import Candle, atr, bollinger, ema, rsi, sma


class IndicatorTests(unittest.TestCase):
    def test_sma_preserves_alignment_and_warmup(self):
        self.assertEqual(sma([1, 2, 3, 4], 3), (None, None, 2.0, 3.0))

    def test_rsi_edge_cases_are_finite(self):
        self.assertEqual(rsi([4] * 20, 14)[-1], 50.0)
        self.assertEqual(rsi(list(range(1, 21)), 14)[-1], 100.0)
        self.assertEqual(rsi(list(range(20, 0, -1)), 14)[-1], 0.0)

    def test_ema_does_not_emit_before_warmup(self):
        self.assertEqual(ema([1, 2, 3], 3), (None, None, 2.0))

    def test_bollinger_flat_series_has_equal_bands(self):
        upper, middle, lower = bollinger([5.0] * 20, 20)
        self.assertEqual((upper[-1], middle[-1], lower[-1]), (5.0, 5.0, 5.0))

    def test_candle_rejects_inconsistent_ohlc(self):
        with self.assertRaises(ValueError):
            Candle(open=10, high=9, low=8, close=9)

    def test_atr_is_aligned_and_finite(self):
        candles = [Candle(10, 11, 9, 10) for _ in range(15)]
        result = atr(candles, 14)
        self.assertIsNone(result[12])
        self.assertEqual(result[13], 2.0)
        self.assertTrue(math.isfinite(result[-1]))

    def test_atr_rejects_boolean_period(self):
        with self.assertRaisesRegex(ValueError, "positive integer"):
            atr([Candle(10, 11, 9, 10)], True)

    def test_extreme_finite_prices_cannot_emit_non_finite_indicator_values(self):
        with self.assertRaisesRegex(ValueError, "non-finite|overflowed"):
            atr([Candle(0.0, 1e308, -1e308, 0.0)], 1)
        with self.assertRaisesRegex(ValueError, "non-finite|overflowed"):
            from signal_assistant.indicators import stochastic
            stochastic([Candle(0.0, 1e308, -1e308, 0.0)], period=1)


class SignalEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = SignalEngine()
        self.timestamp = "2026-12-20T12:00:00+00:00"

    def test_unclear_chart_always_returns_wait(self):
        observation = Observation(tuple(range(100, 140)), self.timestamp, "EUR/USD", "1m", False, True)
        signal = self.engine.analyze(observation)
        self.assertEqual(signal.direction, "WAIT")
        self.assertIsNone(signal.confidence_score)

    def test_stale_or_incomplete_context_returns_wait(self):
        observation = Observation(tuple(range(100, 140)), self.timestamp, None, "1m", True, False)
        signal = self.engine.analyze(observation)
        self.assertEqual(signal.direction, "WAIT")
        self.assertEqual(signal.risk_level, "UNKNOWN")

    def test_short_history_returns_wait(self):
        observation = Observation(tuple(range(10)), self.timestamp, "EUR/USD", "1m", True, True)
        self.assertEqual(self.engine.analyze(observation).direction, "WAIT")

    def test_confidence_is_never_fabricated(self):
        prices = tuple(100 + 0.4 * i + 1.5 * math.sin(i * 0.45) for i in range(80))
        observation = Observation(prices, self.timestamp, "EUR/USD", "1m", True, True)
        signal = self.engine.analyze(observation)
        self.assertIn(signal.direction, {"CALL", "PUT", "WAIT"})
        self.assertIsNone(signal.confidence_score)

    def _upward_observation(self, candle_range=0.2):
        prices = tuple(100 + 0.05 * i + math.sin(i * 0.45) for i in range(90))
        candles = tuple(Candle(value, value + candle_range, value - candle_range, value) for value in prices)
        return Observation(prices, self.timestamp, "EUR/USD", "1m", True, True, candles=candles)

    def test_directional_candidate_requires_multiple_checks_and_atr(self):
        signal = self.engine.analyze(self._upward_observation())
        self.assertEqual(signal.direction, "CALL")
        self.assertEqual(signal.risk_level, "NORMAL")
        self.assertIsNone(signal.confidence_score)
        self.assertGreaterEqual(len(signal.supporting_indicators), 2)

    def test_missing_atr_context_returns_wait(self):
        prices = tuple(100 + 0.05 * i + math.sin(i * 0.45) for i in range(90))
        signal = self.engine.analyze(Observation(prices, self.timestamp, "EUR/USD", "1m", True, True))
        self.assertEqual(signal.direction, "WAIT")
        self.assertEqual(signal.risk_level, "UNKNOWN")

    def test_high_volatility_returns_wait(self):
        signal = self.engine.analyze(self._upward_observation(candle_range=4.0))
        self.assertEqual(signal.direction, "WAIT")
        self.assertEqual(signal.risk_level, "HIGH")
        self.assertEqual(signal.market_condition, "HIGH_VOLATILITY")

    def test_non_finite_price_history_returns_wait(self):
        prices = tuple(float(i + 1) for i in range(39)) + (float("nan"),)
        signal = self.engine.analyze(Observation(prices, self.timestamp, "EUR/USD", "1m", True, True))
        self.assertEqual(signal.direction, "WAIT")

    def test_boolean_close_series_returns_wait(self):
        prices = tuple(float(i + 1) for i in range(39)) + (True,)
        signal = self.engine.analyze(Observation(prices, self.timestamp, "EUR/USD", "1m", True, True))
        self.assertEqual(signal.direction, "WAIT")

    def test_observation_requires_timezone(self):
        with self.assertRaises(ValueError):
            Observation(tuple(range(40)), "2026-12-20T12:00:00", "EUR/USD", "1m", True, True)

    def test_invalid_atr_thresholds_are_rejected(self):
        for threshold in (float("nan"), float("inf"), 0.0, True, 10 ** 309):
            with self.subTest(threshold=threshold), self.assertRaisesRegex(ValueError, "positive finite"):
                SignalEngine(max_atr_fraction=threshold)

    def test_boolean_minimum_history_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "min_history"):
            SignalEngine(min_history=True)


if __name__ == "__main__":
    unittest.main()
