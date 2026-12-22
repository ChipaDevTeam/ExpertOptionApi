# EUR/USD 30-second feed: implementation status

The current increment adds a backend-only Twelve Data WebSocket adapter and an in-memory aggregator for observed EUR/USD ticks. It groups ticks into Unix-aligned 30-second OHLC bars. It never fills missing bars, stores ticks, reads broker credentials, analyzes screenshots, or emits a signal.

## Source and access requirements

Twelve Data documents real-time price events over its WebSocket, including EUR/USD subscription examples and timestamp/price fields. It supports passing the API key in an `X-TD-APIKEY` header. Full WebSocket access requires Pro (individual) or Venture (business); Basic and Grow limit streaming to trial symbols. Confirm current plan access for EUR/USD and the provider's data-use terms before enabling a live deployment.

Twelve Data's documented time-series endpoint starts at one-minute OHLC intervals. The 30-second bars in this adapter are aggregated from live ticks, not retrieved as native history. A fresh installation therefore has no 30-second historical warm-up and stays unusable until at least 35 contiguous completed bars have been observed. Any gap keeps the snapshot incomplete. No future-price accuracy or confidence has been established.

Twelve Data's EUR/USD is an independent reference feed. It is not confirmed to match ExpertOption's non-OTC quote, spread, or candle boundaries. Do not call a result an ExpertOption signal unless the application first reads and verifies the on-screen symbol/price and establishes an acceptable live price match. If the match fails, output `WAIT`.

## Secret and runtime boundary

Configure `TWELVE_DATA_API_KEY` only in the protected backend runtime environment. The adapter uses the documented authorization header. Do not put the key in Android, an APK, source control, a URL, logs, or build artifacts. This code has no deployed backend, so adding the Python dependency does not make a phone connection available.

The live data extra is optional:

```sh
pip install -e ".[live-market-data]"
```

A live connection is not verified until a user-provisioned key with the required Twelve Data entitlement is available. Unit tests use controlled fixtures and a fake WebSocket; they verify parsing and aggregation, not market performance.

## Next gates before displaying signals

1. Add the provider key to a protected backend secret store and run a safe connectivity check that suppresses payloads and secrets.
2. Provide or collect a lawful historical tick dataset for point-in-time warm-up and out-of-sample validation. Without usable history, continue to show `WAIT` until live bars accumulate.
3. Deploy an authenticated HTTPS backend with access control, request limits, consent and retention controls. Do not expose the vendor key to Android.
4. Implement Android chart-region selection and local crop/downscaling, with clear user consent before sending any crop. Match the crop's visible symbol and price against the reference feed.
5. Connect validated observations to the signal engine, evaluate the 30-second horizon on out-of-sample data, include fees/spread/slippage where applicable, and keep confidence `null` until calibrated evaluation supports it.

## Official provider documentation

- [Twelve Data real-time price WebSocket](https://twelvedata.com/docs/websocket/ws-real-time-price)
- [Twelve Data WebSocket getting started and plan limits](https://twelvedata.com/docs/websocket/websocket-getting-started)
- [Twelve Data time-series intervals](https://twelvedata.com/docs/market-data/time-series)
- [OANDA pricing stream](https://developer.oanda.com/rest-live-v20/pricing-ep/) and [OANDA candle granularities](https://developer.oanda.com/rest-live-v20/instrument-df/): these document S30 and streaming quotes, but require an OANDA account identifier and bearer token. EO2 does not use that broker-account API.
