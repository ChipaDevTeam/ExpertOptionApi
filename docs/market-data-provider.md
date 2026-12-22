# Public market-data provider notes

## Provider and scope

The current read-only adapter uses Coinbase Advanced Trade's public candle endpoint:

`GET https://api.coinbase.com/api/v3/brokerage/market/products/{product_id}/candles`

The official reference marks this endpoint public (`security: []`), so the adapter sends no Coinbase API key. It requests an explicitly configured Coinbase spot product ID and a supported candle timeframe. `start` and `end` are Unix timestamps in seconds, encoded as strings. Candle starts are accepted only as integer values or digit-only strings; Boolean and fractional timestamps, off-interval starts, and duplicate timestamps are rejected. Price decimals remain valid, while Boolean, non-finite, non-positive, and nonnumeric prices are rejected. The adapter filters out the still-open candle, sorts returned records chronologically, validates OHLC consistency, and never fills missing intervals.

The current timeframe mapping is `1m`, `5m`, `15m`, `30m`, `1h`, `2h`, `4h`, `6h`, and `1d`, mapped to the documented Advanced Trade values `ONE_MINUTE`, `FIVE_MINUTE`, `FIFTEEN_MINUTE`, `THIRTY_MINUTE`, `ONE_HOUR`, `TWO_HOUR`, `FOUR_HOUR`, `SIX_HOUR`, and `ONE_DAY`. Coinbase documents a maximum of 350 candle buckets per request; the app caps requested *closed* history at 349 so there is room to discard a currently open candle.

## Data-quality policy

A snapshot is complete only when the requested number of candles is present and each adjacent timestamp differs by exactly the selected interval. Coinbase notes that candles may be absent for intervals with no trades; this adapter marks such a history incomplete and does not interpolate. A snapshot is fresh only when the latest completed candle ended no more than two selected intervals ago. The Android client calls the bridge no more than once per minute. These rules describe source freshness, not market correctness or predictive quality. The bridge returns HTTP 503 with an explicit unusable status for stale or incomplete snapshots on both `/v1/market-data` and `/v1/analyze`; the analyze response remains `WAIT` with `confidence_score: null`.

Every snapshot labels the provider and product and includes a note that Coinbase public spot data is **not an ExpertOption quote**. The adapter does not map Coinbase symbols to ExpertOption instruments, does not support OTC or other broker-only assets, and does not claim tick-level realtime delivery. Until chart recognition and an independently validated asset/timeframe match exist, Python's local analysis bridge returns a canonical `WAIT` with no confidence score or supporting directional evidence.

## Bridge boundary

The Python service binds only to `127.0.0.1:8765`. Its `POST /v1/analyze` schema accepts only `capture_active`, `frame_width`, `frame_height`, and `captured_at`; it rejects extra fields such as image/screenshot content. The server validates the `Host` header against the exact loopback address and listening port. Android sends only those metadata fields, after the user grants MediaProjection permission. It does not send frame pixels or broker/account data. A complete and fresh snapshot may be returned by the market-data endpoint, but analysis remains canonical `WAIT` because chart recognition and source-to-broker matching are not implemented. The HTTP endpoint is unauthenticated because it is restricted to the same-device loopback and exposes only public candles plus a forced `WAIT`; it must not be exposed on a LAN or rebound to `0.0.0.0`.

## Verification

Deterministic feed/bridge regressions cover Boolean and fractional timestamps, Boolean/non-finite prices, valid decimal prices, interval alignment, duplicate starts, OHLC consistency, all nine timeframe mappings, malformed JSON, oversized response bodies, timeout and URL errors, non-2xx responses, stale/incomplete HTTP failure behavior, and feed exceptions that keep analyze at `WAIT` with null confidence. These cases use fakes and make no live provider request. An earlier read-only smoke check fetched 35 complete, fresh `BTC-USD` one-minute candles and exercised the local bridge; that historical check does not establish a market-data service-level guarantee or ExpertOption quote equivalence and was not part of the regression run.

## Official references

- Coinbase Advanced Trade — [Get Public Product Candles](https://docs.cdp.coinbase.com/api-reference/advanced-trade-api/rest-api/public/get-public-product-candles). Accessed 2026-12-20. Defines public access, timestamp parameters, candle schema, granularity values, and the 350-candle maximum.
- Coinbase Exchange — [Get product candles](https://docs.cdp.coinbase.com/api-reference/exchange-api/rest-api/products/get-product-candles). Accessed 2026-12-20. Related but distinct endpoint; its documentation separately warns that historical rates can be incomplete and should not be polled frequently. The code uses the Advanced Trade endpoint above, not this Exchange endpoint.
