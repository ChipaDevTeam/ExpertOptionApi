import asyncio
import json
import unittest

from signal_assistant.tick_feed import (
    BAR_SECONDS,
    TickFeedUnavailable,
    ThirtySecondBarAggregator,
    TwelveDataWebSocketFeed,
    parse_twelve_data_event,
)


class TickEventTests(unittest.TestCase):
    def test_price_event_parses_and_matches_exact_requested_pair(self):
        event = {
            "event": "price", "symbol": "EUR/USD", "timestamp": 1_700_000_010,
            "price": "1.08231", "bid": "1.08230", "ask": "1.08232",
        }
        tick = parse_twelve_data_event(json.dumps(event))
        self.assertEqual(tick.symbol, "EUR/USD")
        self.assertEqual(tick.price, 1.08231)
        self.assertEqual(tick.bid, 1.08230)
        self.assertEqual(tick.ask, 1.08232)
        with self.assertRaises(TickFeedUnavailable):
            parse_twelve_data_event({**event, "symbol": "GBP/USD"})

    def test_valid_statuses_are_ignored_and_rejected_subscription_fails_closed(self):
        self.assertIsNone(parse_twelve_data_event({"event": "subscribe-status", "status": "ok", "success": [{"symbol": "EUR/USD"}], "fails": []}))
        self.assertIsNone(parse_twelve_data_event({"event": "heartbeat"}))
        with self.assertRaises(TickFeedUnavailable):
            parse_twelve_data_event({"event": "subscribe-status", "status": "error", "fails": [{"symbol": "EUR/USD"}]})

    def test_bad_timestamp_price_spread_and_oversized_events_are_rejected(self):
        valid = {"event": "price", "symbol": "EUR/USD", "timestamp": 1_700_000_010, "price": "1.08"}
        invalid = (
            {**valid, "timestamp": True},
            {**valid, "timestamp": 1_700_000_010_000},
            {**valid, "price": "NaN"},
            {**valid, "price": False},
            {**valid, "bid": "1.09", "ask": "1.08"},
            {**valid, "bid": "1.08"},
        )
        for event in invalid:
            with self.subTest(event=event), self.assertRaises(TickFeedUnavailable):
                parse_twelve_data_event(event)
        with self.assertRaises(TickFeedUnavailable):
            parse_twelve_data_event(b"x" * 16_385)
        with self.assertRaises(TickFeedUnavailable):
            parse_twelve_data_event("{invalid json")
        for event in ({"event": []}, {"event": "status", "status": []}):
            with self.subTest(event=event), self.assertRaises(TickFeedUnavailable):
                parse_twelve_data_event(event)


class ThirtySecondAggregationTests(unittest.TestCase):
    def build_bars(self, *, skip_index=None, count=36):
        base = 1_700_000_010
        aggregator = ThirtySecondBarAggregator(history=100, min_history=35, max_tick_age_seconds=5)
        last_time = None
        for index in range(count):
            if index == skip_index:
                continue
            event_time = float(base + index * BAR_SECONDS + 1)
            aggregator.add(parse_twelve_data_event({
                "event": "price", "symbol": "EUR/USD", "timestamp": event_time,
                "price": 1.08000 + index * 0.00001,
            }), now=event_time)
            # A second tick updates the same bar and validates open/high/low/close aggregation.
            if index == 0:
                aggregator.add(parse_twelve_data_event({
                    "event": "price", "symbol": "EUR/USD", "timestamp": event_time + 10,
                    "price": 1.08100,
                }), now=event_time + 10)
                last_time = event_time + 10
            else:
                last_time = event_time
        return aggregator, last_time

    def test_bars_use_observed_ticks_and_only_close_after_next_bucket(self):
        aggregator, last_time = self.build_bars()
        snapshot = aggregator.snapshot(now=last_time)
        self.assertTrue(snapshot.fresh)
        self.assertTrue(snapshot.complete)
        self.assertEqual(snapshot.provider, "twelve_data_realtime_tick")
        self.assertEqual(snapshot.product_id, "EUR/USD")
        self.assertEqual(snapshot.timeframe, "30s")
        self.assertEqual(len(snapshot.candles), 35)
        self.assertEqual(snapshot.candles[0].high, 1.081)
        self.assertEqual(snapshot.candles[0].close, 1.081)
        self.assertAlmostEqual(snapshot.candles[1].open, 1.08001)
        self.assertTrue(any("not an ExpertOption venue quote" in note for note in snapshot.quality_notes))

    def test_missing_30_second_bucket_is_not_interpolated(self):
        aggregator, last_time = self.build_bars(skip_index=10)
        snapshot = aggregator.snapshot(now=last_time)
        self.assertFalse(snapshot.complete)
        self.assertEqual(len(snapshot.candles), 34)
        self.assertTrue(any("gaps" in note for note in snapshot.quality_notes))

    def test_stale_future_wrong_symbol_and_out_of_order_ticks_are_rejected(self):
        base = 1_700_000_010.0
        aggregator = ThirtySecondBarAggregator(max_tick_age_seconds=5)
        make_tick = lambda ts, symbol="EUR/USD": parse_twelve_data_event({"event": "price", "symbol": symbol, "timestamp": ts, "price": "1.08"})
        with self.assertRaises(TickFeedUnavailable):
            aggregator.add(make_tick(base), now=base + 6)
        with self.assertRaises(TickFeedUnavailable):
            aggregator.add(make_tick(base + 10), now=base)
        with self.assertRaises(TickFeedUnavailable):
            aggregator.add(make_tick(base, "GBP/USD"), now=base)
        aggregator.add(make_tick(base + 10), now=base + 10)
        with self.assertRaises(TickFeedUnavailable):
            aggregator.add(make_tick(base + 9), now=base + 10)

    def test_snapshot_fails_closed_until_history_is_warmed_or_feed_is_fresh(self):
        aggregator = ThirtySecondBarAggregator(history=40, min_history=35)
        empty = aggregator.snapshot(now=1_700_000_000)
        self.assertFalse(empty.fresh)
        self.assertFalse(empty.complete)
        aggregator, last_time = self.build_bars(count=2)
        stale = aggregator.snapshot(now=last_time + 10)
        self.assertFalse(stale.fresh)
        self.assertFalse(stale.complete)


class FakeSocket:
    def __init__(self, messages):
        self.messages = iter(messages)
        self.sent = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return False

    async def send(self, message):
        self.sent.append(message)

    def __aiter__(self):
        return self

    async def __anext__(self):
        try:
            return next(self.messages)
        except StopIteration:
            raise StopAsyncIteration


class WebSocketFeedTests(unittest.TestCase):
    def test_api_key_is_sent_in_header_not_url_or_subscription_body(self):
        key = "test-secret-not-for-logs"
        socket = FakeSocket([
            json.dumps({"event": "subscribe-status", "status": "ok", "fails": []}),
            json.dumps({"event": "price", "symbol": "EUR/USD", "timestamp": 1_700_000_010, "price": "1.08"}),
        ])
        calls = []

        def connector(uri, **kwargs):
            calls.append((uri, kwargs))
            return socket

        async def collect():
            feed = TwelveDataWebSocketFeed(api_key=key, connection_factory=connector)
            return [tick async for tick in feed.ticks()]

        ticks = asyncio.run(collect())
        self.assertEqual(len(ticks), 1)
        uri, kwargs = calls[0]
        self.assertEqual(uri, "wss://ws.twelvedata.com/v1/quotes/price")
        self.assertEqual(kwargs["additional_headers"]["X-TD-APIKEY"], key)
        self.assertNotIn(key, uri)
        self.assertNotIn(key, socket.sent[0])
        self.assertEqual(json.loads(socket.sent[0])["params"]["symbols"][0]["symbol"], "EUR/USD")

    def test_missing_key_and_otc_symbol_are_rejected_before_connecting(self):
        with self.assertRaises(TickFeedUnavailable):
            TwelveDataWebSocketFeed(api_key="")
        with self.assertRaises(ValueError):
            TwelveDataWebSocketFeed(api_key="not-a-real-key", symbol="EUR/USD-OTC")
        with self.assertRaises(ValueError):
            TwelveDataWebSocketFeed(api_key="not-a-real-key", symbol="EUR/USD?key=x")


if __name__ == "__main__":
    unittest.main()
