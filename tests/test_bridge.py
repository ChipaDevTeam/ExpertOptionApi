import json
import threading
import unittest
from datetime import datetime, timezone
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from unittest.mock import patch

from signal_assistant.bridge import create_server
from signal_assistant.engine import Signal
from signal_assistant.indicators import Candle
from signal_assistant.market_feed import MarketSnapshot, PROVIDER_ID


class FakeFeed:
    provider = PROVIDER_ID
    product_id = "BTC-USD"
    timeframe = "1m"

    def __init__(self, fresh=True, complete=True, error=None):
        self.fresh = fresh
        self.complete = complete
        self.error = error

    def fetch(self):
        if self.error is not None:
            raise self.error
        now = int(datetime.now(timezone.utc).timestamp())
        candles = tuple(
            Candle(100 + i, 102 + i, 99 + i, 101 + i, now - (90 - i) * 60)
            for i in range(90)
        )
        return MarketSnapshot(
            provider=PROVIDER_ID,
            product_id=self.product_id,
            timeframe=self.timeframe,
            interval_seconds=60,
            fetched_at=datetime.now(timezone.utc).isoformat(),
            candles=candles,
            fresh=self.fresh,
            complete=self.complete,
            quality_notes=("Coinbase public spot data; not an ExpertOption quote.",),
        )


class LocalBridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = create_server(FakeFeed(), port=0)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def post(self, payload):
        request = Request(
            self.base + "/v1/analyze",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        return urlopen(request, timeout=2)

    def test_server_refuses_non_loopback_binding(self):
        with self.assertRaises(ValueError):
            create_server(FakeFeed(), host="0.0.0.0", port=0)

    def test_health_and_market_data_endpoints(self):
        with urlopen(self.base + "/healthz", timeout=2) as response:
            health = json.loads(response.read())
        self.assertEqual(health["status"], "ok")
        self.assertEqual(health["market_feed"]["product_id"], "BTC-USD")
        with urlopen(self.base + "/v1/market-data", timeout=2) as response:
            market = json.loads(response.read())
        self.assertEqual(market["market"]["provider"], PROVIDER_ID)
        self.assertEqual(len(market["market"]["candles"]), 90)

    def test_stale_or_incomplete_snapshots_are_503_and_wait(self):
        payload = {
            "capture_active": True,
            "frame_width": 1080,
            "frame_height": 2400,
            "captured_at": datetime.now(timezone.utc).isoformat(),
        }
        for fresh, complete in ((False, True), (True, False)):
            with self.subTest(fresh=fresh, complete=complete):
                server = create_server(FakeFeed(fresh=fresh, complete=complete), port=0)
                thread = threading.Thread(target=server.serve_forever, daemon=True)
                thread.start()
                base = f"http://127.0.0.1:{server.server_port}"
                try:
                    with self.assertRaises(HTTPError) as market_error:
                        urlopen(base + "/v1/market-data", timeout=2)
                    self.assertEqual(market_error.exception.code, 503)
                    market_body = json.loads(market_error.exception.read())
                    self.assertEqual(market_body["status"], "unusable")
                    self.assertIn("market", market_body)

                    request = Request(
                        base + "/v1/analyze",
                        data=json.dumps(payload).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with self.assertRaises(HTTPError) as analyze_error:
                        urlopen(request, timeout=2)
                    self.assertEqual(analyze_error.exception.code, 503)
                    analyze_body = json.loads(analyze_error.exception.read())
                    self.assertEqual(analyze_body["status"], "market_data_unusable")
                    self.assertEqual(analyze_body["signal"]["direction"], "WAIT")
                    self.assertIsNone(analyze_body["signal"]["confidence_score"])
                finally:
                    server.shutdown()
                    server.server_close()
                    thread.join(timeout=2)

    def test_feed_exception_returns_unavailable_and_explicit_wait(self):
        server = create_server(FakeFeed(error=OSError("offline")), port=0)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{server.server_port}"
        payload = {
            "capture_active": True,
            "frame_width": 1080,
            "frame_height": 2400,
            "captured_at": datetime.now(timezone.utc).isoformat(),
        }
        try:
            with self.assertRaises(HTTPError) as market_error:
                urlopen(base + "/v1/market-data", timeout=2)
            self.assertEqual(market_error.exception.code, 503)
            self.assertEqual(json.loads(market_error.exception.read())["status"], "unavailable")

            request = Request(
                base + "/v1/analyze",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with self.assertRaises(HTTPError) as analyze_error:
                urlopen(request, timeout=2)
            self.assertEqual(analyze_error.exception.code, 503)
            body = json.loads(analyze_error.exception.read())
            self.assertEqual(body["status"], "market_data_unavailable")
            self.assertEqual(body["signal"]["direction"], "WAIT")
            self.assertIsNone(body["signal"]["confidence_score"])
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)

    def test_mismatched_host_header_is_rejected_for_get_and_post(self):
        request = Request(self.base + "/healthz", headers={"Host": "attacker.example"})
        with self.assertRaises(HTTPError) as caught:
            urlopen(request, timeout=2)
        self.assertEqual(caught.exception.code, 421)
        self.assertIn(b"invalid_host", caught.exception.read())
        request = Request(
            self.base + "/v1/analyze",
            data=b"{}",
            headers={"Host": "attacker.example", "Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(HTTPError) as caught:
            urlopen(request, timeout=2)
        self.assertEqual(caught.exception.code, 421)

    def test_analysis_accepts_metadata_only_and_forces_wait(self):
        payload = {
            "capture_active": True,
            "frame_width": 1080,
            "frame_height": 2400,
            "captured_at": datetime.now(timezone.utc).isoformat(),
        }
        with self.post(payload) as response:
            body = json.loads(response.read())
        self.assertEqual(body["signal"]["direction"], "WAIT")
        self.assertIsNone(body["signal"]["confidence_score"])
        self.assertFalse(body["capture"]["pixels_received"])
        self.assertEqual(body["market"]["provider"], PROVIDER_ID)

    @patch("signal_assistant.bridge.SignalEngine")
    def test_directional_candidate_is_fully_suppressed(self, engine_class):
        engine_class.return_value.analyze.return_value = Signal(
            direction="CALL",
            asset_name="UNVALIDATED-CHART-ASSET",
            timeframe="99m",
            timestamp=datetime.now(timezone.utc).isoformat(),
            confidence_score=0.99,
            supporting_indicators=("test vote",),
            trend_direction="UP",
            market_condition="TRENDING",
            risk_level="NORMAL",
            explanation="Candidate only; must be suppressed.",
            review_condition="Never auto-trade.",
            quality_notes=("directional candidate note must not leak",),
        )
        payload = {
            "capture_active": True,
            "frame_width": 1080,
            "frame_height": 2400,
            "captured_at": datetime.now(timezone.utc).isoformat(),
        }
        with self.post(payload) as response:
            body = json.loads(response.read())
        signal = body["signal"]
        self.assertEqual(signal["direction"], "WAIT")
        self.assertIsNone(signal["confidence_score"])
        self.assertEqual(signal["supporting_indicators"], [])
        self.assertEqual(signal["asset_name"], "BTC-USD")
        self.assertEqual(signal["timeframe"], "1m")
        self.assertEqual(signal["trend_direction"], "UNKNOWN")
        self.assertEqual(signal["market_condition"], "UNKNOWN")
        self.assertEqual(signal["risk_level"], "UNKNOWN")
        self.assertNotIn("directional candidate note must not leak", signal["quality_notes"])

    def test_image_or_extra_fields_are_rejected(self):
        payload = {
            "capture_active": True,
            "frame_width": 1080,
            "frame_height": 2400,
            "captured_at": datetime.now(timezone.utc).isoformat(),
            "image": "not-accepted",
        }
        with self.assertRaises(HTTPError) as caught:
            self.post(payload)
        self.assertEqual(caught.exception.code, 400)
        self.assertIn(b"metadata_only_fields_required", caught.exception.read())

    def test_inactive_or_timezone_naive_capture_is_rejected(self):
        payload = {
            "capture_active": False,
            "frame_width": 1080,
            "frame_height": 2400,
            "captured_at": datetime.now(timezone.utc).isoformat(),
        }
        with self.assertRaises(HTTPError) as caught:
            self.post(payload)
        self.assertEqual(caught.exception.code, 400)
        payload["capture_active"] = True
        payload["captured_at"] = "2026-12-20T19:00:00"
        with self.assertRaises(HTTPError) as caught:
            self.post(payload)
        self.assertEqual(caught.exception.code, 400)


if __name__ == "__main__":
    unittest.main()
