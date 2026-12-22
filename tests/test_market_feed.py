import json
import unittest
from urllib.error import URLError
from urllib.parse import parse_qs, urlsplit

from signal_assistant.market_feed import CoinbasePublicFeed, FeedUnavailable, PROVIDER_ID, TIMEFRAMES


class FakeResponse:
    def __init__(self, payload, status=200):
        self.status = status
        self.payload = payload if isinstance(payload, bytes) else json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self, size=-1):
        return self.payload if size < 0 else self.payload[:size]


def candles_payload(now, count=35, gap_at=None, include_open=True):
    start = now - count * 60
    candles = []
    for index in range(count):
        if index == gap_at:
            continue
        close = 100.0 + index
        candles.append({
            "start": str(start + index * 60),
            "open": str(close - 0.5),
            "high": str(close + 1.0),
            "low": str(close - 1.0),
            "close": str(close),
            "volume": "1",
        })
    if include_open:
        candles.append({
            "start": str(now), "open": "999", "high": "1000", "low": "998", "close": "999", "volume": "1"
        })
    return {"candles": list(reversed(candles))}


class MarketFeedTests(unittest.TestCase):
    def setUp(self):
        self.now = 1_700_000_040  # aligned to a minute boundary
        self.requests = []

    def opener_for(self, payload, status=200):
        def opener(request, timeout):
            self.requests.append((request, timeout))
            return FakeResponse(payload, status=status)
        return opener

    def opener_raising(self, error):
        def opener(request, timeout):
            self.requests.append((request, timeout))
            raise error
        return opener

    def test_public_feed_parses_sorted_closed_candles_without_auth(self):
        feed = CoinbasePublicFeed(
            "BTC-USD", "1m", history=35, opener=self.opener_for(candles_payload(self.now)), clock=lambda: self.now
        )
        snapshot = feed.fetch()
        request, timeout = self.requests[0]
        query = parse_qs(urlsplit(request.full_url).query)
        self.assertEqual(snapshot.provider, PROVIDER_ID)
        self.assertEqual(snapshot.product_id, "BTC-USD")
        self.assertEqual(len(snapshot.candles), 35)
        self.assertTrue(snapshot.fresh)
        self.assertTrue(snapshot.complete)
        self.assertEqual(snapshot.candles[0].close, 100.0)
        self.assertEqual(snapshot.candles[-1].close, 134.0)
        self.assertEqual(query["granularity"], ["ONE_MINUTE"])
        self.assertEqual(query["limit"], ["36"])
        self.assertEqual(query["start"], [str(self.now - 36 * 60)])
        self.assertEqual(query["end"], [str(self.now)])
        self.assertNotIn("Authorization", request.headers)
        self.assertGreater(timeout, 0)
        self.assertTrue(any("not an ExpertOption quote" in note for note in snapshot.quality_notes))

    def test_missing_bucket_is_reported_and_not_interpolated(self):
        feed = CoinbasePublicFeed(
            "ETH-USD", history=35,
            opener=self.opener_for(candles_payload(self.now, gap_at=10)), clock=lambda: self.now
        )
        snapshot = feed.fetch()
        self.assertEqual(len(snapshot.candles), 34)
        self.assertFalse(snapshot.complete)
        self.assertTrue(any("no candles were interpolated" in note for note in snapshot.quality_notes))

    def test_partial_current_candle_is_excluded(self):
        feed = CoinbasePublicFeed(
            "BTC-USD", history=35, opener=self.opener_for(candles_payload(self.now)), clock=lambda: self.now
        )
        snapshot = feed.fetch()
        self.assertLessEqual(snapshot.candles[-1].timestamp + 60, self.now)

    def test_old_completed_candles_are_marked_stale(self):
        feed = CoinbasePublicFeed(
            "BTC-USD", history=35,
            opener=self.opener_for(candles_payload(self.now)), clock=lambda: self.now + 300
        )
        snapshot = feed.fetch()
        self.assertTrue(snapshot.complete)
        self.assertFalse(snapshot.fresh)
        self.assertTrue(any("stale" in note for note in snapshot.quality_notes))

    def test_boolean_and_fractional_timestamps_are_rejected(self):
        for invalid_timestamp in (True, self.now - 35 * 60 + 0.5, f"{self.now - 35 * 60}.5"):
            with self.subTest(timestamp=invalid_timestamp):
                payload = candles_payload(self.now)
                payload["candles"][-1]["start"] = invalid_timestamp
                feed = CoinbasePublicFeed(
                    "BTC-USD", history=35, opener=self.opener_for(payload), clock=lambda: self.now
                )
                with self.assertRaises(FeedUnavailable):
                    feed.fetch()

    def test_boolean_ohlc_values_are_rejected(self):
        payload = candles_payload(self.now)
        candle = payload["candles"][-1]
        for field in ("open", "high", "low", "close"):
            candle[field] = True
        feed = CoinbasePublicFeed(
            "BTC-USD", history=35, opener=self.opener_for(payload), clock=lambda: self.now
        )
        with self.assertRaises(FeedUnavailable):
            feed.fetch()

    def test_candle_start_must_align_to_selected_interval(self):
        payload = candles_payload(self.now)
        candle = payload["candles"][-1]
        candle["start"] = str(int(candle["start"]) + 1)
        feed = CoinbasePublicFeed(
            "BTC-USD", history=35, opener=self.opener_for(payload), clock=lambda: self.now
        )
        with self.assertRaises(FeedUnavailable):
            feed.fetch()

    def test_duplicate_candle_timestamps_are_rejected(self):
        payload = candles_payload(self.now)
        payload["candles"].append(dict(payload["candles"][-1]))
        feed = CoinbasePublicFeed(
            "BTC-USD", history=35, opener=self.opener_for(payload), clock=lambda: self.now
        )
        with self.assertRaises(FeedUnavailable):
            feed.fetch()

    def test_finite_fractional_decimal_prices_remain_valid(self):
        payload = candles_payload(self.now)
        candle = payload["candles"][-1]
        candle.update({"open": "100.25", "high": "101.00", "low": "99.50", "close": "100.75"})
        feed = CoinbasePublicFeed(
            "BTC-USD", history=35, opener=self.opener_for(payload), clock=lambda: self.now
        )
        snapshot = feed.fetch()
        self.assertTrue(snapshot.complete)
        self.assertEqual(snapshot.candles[0].open, 100.25)

    def test_product_and_timeframe_are_validated(self):
        for product in ("BTC/USD", "https://example.test", "BTC-USD?x=1", ""):
            with self.subTest(product=product), self.assertRaises(ValueError):
                CoinbasePublicFeed(product)
        with self.assertRaises(ValueError):
            CoinbasePublicFeed("BTC-USD", "7m")

    def test_timeframes_use_documented_advanced_trade_granularities(self):
        expected = {
            "1m": ("ONE_MINUTE", 60),
            "5m": ("FIVE_MINUTE", 300),
            "15m": ("FIFTEEN_MINUTE", 900),
            "30m": ("THIRTY_MINUTE", 1_800),
            "1h": ("ONE_HOUR", 3_600),
            "2h": ("TWO_HOUR", 7_200),
            "4h": ("FOUR_HOUR", 14_400),
            "6h": ("SIX_HOUR", 21_600),
            "1d": ("ONE_DAY", 86_400),
        }
        self.assertEqual(TIMEFRAMES, expected)

    def test_invalid_or_unsuccessful_upstream_response_fails_closed(self):
        feed = CoinbasePublicFeed("BTC-USD", opener=self.opener_for({"error": "unavailable"}), clock=lambda: self.now)
        with self.assertRaises(FeedUnavailable):
            feed.fetch()
        feed = CoinbasePublicFeed(
            "BTC-USD", opener=self.opener_for({"candles": []}, status=503), clock=lambda: self.now
        )
        with self.assertRaises(FeedUnavailable):
            feed.fetch()

    def test_malformed_json_and_oversized_response_fail_closed(self):
        for response in (b"{not-json", b"x" * 1_048_577):
            with self.subTest(response_length=len(response)):
                feed = CoinbasePublicFeed(
                    "BTC-USD", opener=self.opener_for(response), clock=lambda: self.now
                )
                with self.assertRaises(FeedUnavailable):
                    feed.fetch()

    def test_timeout_and_url_errors_fail_closed(self):
        for error in (TimeoutError("timeout"), URLError("offline")):
            with self.subTest(error=type(error).__name__):
                feed = CoinbasePublicFeed(
                    "BTC-USD", opener=self.opener_raising(error), clock=lambda: self.now
                )
                with self.assertRaises(FeedUnavailable):
                    feed.fetch()

    def test_nonfinite_prices_and_inconsistent_ohlc_fail_closed(self):
        invalid_payloads = []
        nonfinite = candles_payload(self.now)
        nonfinite["candles"][-1]["close"] = "NaN"
        invalid_payloads.append(nonfinite)
        inconsistent = candles_payload(self.now)
        inconsistent["candles"][-1]["high"] = "1"
        invalid_payloads.append(inconsistent)
        for payload in invalid_payloads:
            with self.subTest(candle=payload["candles"][-1]):
                feed = CoinbasePublicFeed(
                    "BTC-USD", opener=self.opener_for(payload), clock=lambda: self.now
                )
                with self.assertRaises(FeedUnavailable):
                    feed.fetch()


if __name__ == "__main__":
    unittest.main()
