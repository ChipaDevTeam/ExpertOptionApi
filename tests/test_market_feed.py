import json
import unittest
from urllib.parse import parse_qs, urlsplit

from signal_assistant.market_feed import CoinbasePublicFeed, FeedUnavailable, PROVIDER_ID, TIMEFRAMES


class FakeResponse:
    def __init__(self, payload, status=200):
        self.status = status
        self.payload = json.dumps(payload).encode("utf-8")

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

    def test_product_and_timeframe_are_validated(self):
        for product in ("BTC/USD", "https://example.test", "BTC-USD?x=1", ""):
            with self.subTest(product=product), self.assertRaises(ValueError):
                CoinbasePublicFeed(product)
        with self.assertRaises(ValueError):
            CoinbasePublicFeed("BTC-USD", "7m")

    def test_timeframes_use_documented_advanced_trade_granularities(self):
        documented = {
            "ONE_MINUTE", "FIVE_MINUTE", "FIFTEEN_MINUTE", "THIRTY_MINUTE",
            "ONE_HOUR", "TWO_HOUR", "FOUR_HOUR", "SIX_HOUR", "ONE_DAY",
        }
        self.assertTrue(set(value[0] for value in TIMEFRAMES.values()).issubset(documented))
        self.assertEqual(TIMEFRAMES["4h"], ("FOUR_HOUR", 14_400))

    def test_invalid_or_unsuccessful_upstream_response_fails_closed(self):
        feed = CoinbasePublicFeed("BTC-USD", opener=self.opener_for({"error": "unavailable"}), clock=lambda: self.now)
        with self.assertRaises(FeedUnavailable):
            feed.fetch()
        feed = CoinbasePublicFeed(
            "BTC-USD", opener=self.opener_for({"candles": []}, status=503), clock=lambda: self.now
        )
        with self.assertRaises(FeedUnavailable):
            feed.fetch()


if __name__ == "__main__":
    unittest.main()
