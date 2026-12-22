"""Loopback-only bridge from the Android companion to Python analysis.

Only frame metadata is accepted. Screenshots, pixels, broker credentials, and
order actions are deliberately outside this API. Analysis remains WAIT until a
validated chart-reading module exists.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import urlsplit

from .engine import Observation, SignalEngine
from .market_feed import CoinbasePublicFeed, MarketSnapshot, TIMEFRAMES


LOOPBACK_HOST = "127.0.0.1"
DEFAULT_PORT = 8765
MAX_REQUEST_BYTES = 4096
MAX_FRAME_DIMENSION = 16384


class BridgeHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True
    block_on_close = False


def create_server(feed: Any, host: str = LOOPBACK_HOST, port: int = DEFAULT_PORT) -> BridgeHTTPServer:
    """Create a server bound exclusively to IPv4 loopback."""
    if host != LOOPBACK_HOST:
        raise ValueError("The Python bridge may bind only to 127.0.0.1")

    class Handler(BaseHTTPRequestHandler):
        server_version = "EO2LocalBridge/1"
        sys_version = ""

        def log_message(self, _format: str, *args: Any) -> None:
            # Do not log capture metadata or request content.
            return

        def _valid_host(self) -> bool:
            expected = f"{LOOPBACK_HOST}:{self.server.server_port}"
            return self.headers.get("Host", "").lower() == expected

        def _send_json(self, status: int, payload: dict[str, Any]) -> None:
            body = json.dumps(payload, separators=(",", ":"), allow_nan=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def _snapshot(self) -> MarketSnapshot:
            return feed.fetch()

        def do_GET(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
            if not self._valid_host():
                self._send_json(421, {"status": "invalid_host"})
                return
            path = urlsplit(self.path).path
            if path == "/healthz":
                config = {
                    "provider": getattr(feed, "provider", "coinbase_advanced_trade_public"),
                    "product_id": getattr(feed, "product_id", None),
                    "timeframe": getattr(feed, "timeframe", None),
                }
                self._send_json(200, {"status": "ok", "api_version": 1, "market_feed": config})
                return
            if path == "/v1/market-data":
                try:
                    snapshot = self._snapshot()
                except Exception:
                    self._send_json(503, {"status": "unavailable", "error": "market_data_unavailable"})
                    return
                if not snapshot.fresh or not snapshot.complete:
                    self._send_json(
                        503,
                        {
                            "status": "unusable",
                            "error": "market_snapshot_stale_or_incomplete",
                            "market": snapshot.to_dict(),
                        },
                    )
                    return
                self._send_json(200, {"status": "ok", "market": snapshot.to_dict()})
                return
            self._send_json(404, {"status": "not_found"})

        def do_POST(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
            if not self._valid_host():
                self._send_json(421, {"status": "invalid_host"})
                return
            if urlsplit(self.path).path != "/v1/analyze":
                self._send_json(404, {"status": "not_found"})
                return
            content_type = self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
            if content_type != "application/json":
                self._send_json(415, {"status": "invalid_content_type"})
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                self._send_json(400, {"status": "invalid_content_length"})
                return
            if length <= 0 or length > MAX_REQUEST_BYTES:
                self._send_json(413 if length > MAX_REQUEST_BYTES else 400, {"status": "invalid_request_size"})
                return
            try:
                payload = json.loads(self.rfile.read(length))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._send_json(400, {"status": "invalid_json"})
                return
            expected = {"capture_active", "frame_width", "frame_height", "captured_at"}
            if not isinstance(payload, dict) or set(payload) != expected:
                self._send_json(400, {"status": "metadata_only_fields_required"})
                return
            if payload.get("capture_active") is not True:
                self._send_json(400, {"status": "capture_not_active"})
                return
            width, height = payload.get("frame_width"), payload.get("frame_height")
            if (
                not isinstance(width, int)
                or isinstance(width, bool)
                or not isinstance(height, int)
                or isinstance(height, bool)
                or width < 320
                or height < 200
                or width > MAX_FRAME_DIMENSION
                or height > MAX_FRAME_DIMENSION
            ):
                self._send_json(400, {"status": "invalid_frame_dimensions"})
                return
            captured_at = payload.get("captured_at")
            if not isinstance(captured_at, str):
                self._send_json(400, {"status": "invalid_capture_timestamp"})
                return
            try:
                parsed_timestamp = datetime.fromisoformat(captured_at.replace("Z", "+00:00"))
            except ValueError:
                self._send_json(400, {"status": "invalid_capture_timestamp"})
                return
            if parsed_timestamp.tzinfo is None:
                self._send_json(400, {"status": "capture_timestamp_requires_timezone"})
                return

            try:
                snapshot = self._snapshot()
            except Exception:
                self._send_json(
                    503,
                    {
                        "status": "market_data_unavailable",
                        "signal": {
                            "direction": "WAIT",
                            "confidence_score": None,
                            "explanation": "No verified fresh market data is available.",
                        },
                    },
                )
                return

            if not snapshot.fresh or not snapshot.complete:
                self._send_json(
                    503,
                    {
                        "status": "market_data_unusable",
                        "error": "market_snapshot_stale_or_incomplete",
                        "bridge_api_version": 1,
                        "signal": {
                            "direction": "WAIT",
                            "confidence_score": None,
                            "explanation": "Market data is stale or incomplete; no directional result is available.",
                        },
                        "market": snapshot.summary(),
                    },
                )
                return

            # No chart pixels or OCR are sent. Do not let caller metadata claim
            # chart readability; directional signals are disabled until CV exists.
            observation = Observation(
                closes=tuple(candle.close for candle in snapshot.candles),
                observed_at=snapshot.fetched_at,
                asset_name=snapshot.product_id,
                timeframe=snapshot.timeframe,
                chart_readable=False,
                data_fresh=snapshot.fresh and snapshot.complete,
                source=snapshot.provider,
                quality_notes=snapshot.quality_notes + (
                    "Android sent frame metadata only; chart pixels were not transmitted or analyzed.",
                ),
                candles=snapshot.candles,
            )
            SignalEngine().analyze(observation)
            # Canonicalize the response rather than merely overwriting the
            # direction; no future candidate may leak confidence or evidence.
            safe_signal = {
                "direction": "WAIT",
                "asset_name": snapshot.product_id,
                "timeframe": snapshot.timeframe,
                "timestamp": snapshot.fetched_at,
                "confidence_score": None,
                "supporting_indicators": [],
                "trend_direction": "UNKNOWN",
                "market_condition": "UNKNOWN",
                "risk_level": "UNKNOWN",
                "explanation": "Chart recognition and asset matching are not implemented; no directional recommendation is produced.",
                "review_condition": "Re-evaluate only after a new, complete, validated chart observation.",
                "quality_notes": list(snapshot.quality_notes) + [
                    "Any directional candidate is suppressed by the bridge until chart validation exists."
                ],
            }
            self._send_json(
                200,
                {
                    "status": "ok",
                    "bridge_api_version": 1,
                    "signal": safe_signal,
                    "market": snapshot.summary(),
                    "capture": {"metadata_received": True, "pixels_received": False},
                },
            )

    return BridgeHTTPServer((host, port), Handler)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run EO2's read-only loopback Python market-data bridge")
    parser.add_argument("--product-id", required=True, help="Explicit Coinbase spot product, e.g. BTC-USD")
    parser.add_argument("--timeframe", choices=tuple(TIMEFRAMES), default="1m")
    parser.add_argument("--history", type=int, default=90, help="Closed candles to request (35-349)")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    args = parser.parse_args(argv)
    try:
        feed = CoinbasePublicFeed(args.product_id, args.timeframe, history=args.history)
        server = create_server(feed, port=args.port)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(f"EO2 local bridge listening at http://{LOOPBACK_HOST}:{args.port}; product={args.product_id}, timeframe={args.timeframe}", file=sys.stderr)
    print("Only loopback is exposed; no screenshots or broker credentials are accepted; signals remain WAIT without chart recognition.", file=sys.stderr)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
