# EO2 Signal Assistant

A signal-only analysis project for manually observing trading charts. The assistant does **not** place orders, click broker controls, log in to ExpertOption, or use private broker endpoints. A human remains responsible for every decision.

> **Status: experimental / incomplete.** Python now has a read-only Coinbase Advanced Trade public candle adapter and a loopback bridge for Android. Android sends only capture metadata, not pixels. The app still cannot recognize chart/candlestick content, so the signal stays at `WAIT`; Coinbase spot prices are not ExpertOption quotes.

## Repository contents

- `signal_assistant/`: standard-library indicators, conservative signal gate, SQLite journal, optional Gemini adapter, public Coinbase candle feed, and loopback bridge.
- `android/`: Kotlin/Jetpack Compose Android scaffold, user-consented capture service, and a `WAIT` overlay.
- `tests/`: offline Python tests for indicators, public-feed parsing, bridge API, signal gates, and safety boundaries.
- `docs/technical-audit.md`: Stage 1 repository/security audit.
- `docs/architecture.md`: staged architecture and safety boundaries.
- `docs/market-data-provider.md`: Coinbase public candle API scope, data-quality policy, and bridge boundary.
- `docs/gemini-provider.md`: optional Gemini setup and data-handling notes.

The original `ExpertOptionAPI` distribution name and `ExpertOptionAPI.expert` import surface are retained for compatibility, while every legacy broker/network/order entry point fails closed. The independent `signal_assistant` package is also included in that distribution and performs local signal-only analysis. The unofficial legacy API must not be used to access accounts or private endpoints.

## Python setup

Requires Python 3.10 or later.

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
python -m pip install --upgrade pip
pip install -e ".[test]"
python -m pytest -q
```

The analysis core uses the Python standard library. Gemini support is optional:

```bash
pip install -e ".[gemini]"
export GEMINI_API_KEY="your-key"
export GEMINI_MODEL="a-model-enabled-for-your-project"
```

Do not commit `.env` files, API keys, screenshots, or account credentials. Gemini receives only the structured signal summary requested by the provider; it is not sent chart images. The provider uses non-stored requests where supported; review `docs/gemini-provider.md` before enabling it.

## Public market feed and Android-Python bridge

The optional feed uses Coinbase Advanced Trade's public REST candles for an explicitly selected Coinbase spot product; it needs no Coinbase API key and is **not** an ExpertOption quote, an OTC feed, or a tick-level stream. In Termux on the same phone, start the Python process and leave it running:

```bash
python -m signal_assistant.bridge --product-id BTC-USD --timeframe 1m
```

The bridge binds only to `127.0.0.1:8765`. Check `http://127.0.0.1:8765/healthz` or read candles from `/v1/market-data`. Once the user grants MediaProjection consent, Android attempts `/v1/analyze` at most once per minute, sending only capture-active state, frame dimensions, and a timestamp. The Python bridge never receives pixels and currently hard-forces `WAIT` because no chart recognition is implemented. Do not expose this local HTTP service to a LAN or use this Coinbase data as if it matched a broker quote.

## Android setup and limitations

Open the `android/` directory in Android Studio with JDK 17 and Android SDK 35 installed, then build the `app` module. Grant screen-capture permission only through Android's system dialog. Capture runs in a foreground service, frames are inspected in memory and closed, and the user can stop the service from the app or its notification. Revoking capture permission ends the session. Overlay use separately requires the Android “Display over other apps” permission.

**Screen capture remains experimental.** The current frame-quality gate checks dimensions/buffer availability only; it does not recognize charts. No screenshot is saved or uploaded; the Android bridge sends only metadata to a same-device Python service. The overlay only displays `WAIT`; chart recognition and validated price extraction are not implemented. See [Android capture status](docs/android-capture.md) for untested scenarios. This repository currently has no Gradle wrapper, and the local environment has no Android SDK, so no local APK build or device lifecycle test is claimed. GitHub Actions builds and tests the Android project.

## Safety and limitations

- Output choices are `CALL`, `PUT`, or `WAIT`; uncertainty, stale/unreadable data, or conflicting evidence should lead to `WAIT`.
- Confidence is intentionally uncalibrated and shown as unavailable. No accuracy or profitability claims are made.
- A journal entry is not an outcome label. Performance statistics require an explicit evaluation rule and verified subsequent market data.
- There is no automated execution, broker authentication, or screen upload. The read-only Coinbase spot feed is separate from ExpertOption and is not used to claim chart-derived directional signals.
- Signals are experimental analysis, not financial advice. Binary options and leveraged products can result in total loss.

## Development checks

```bash
python -m pytest -q
python -m compileall -q signal_assistant tests ExpertOptionAPI
```

Android build and JVM tests are exercised by `.github/workflows/android-build.yml`; see its run status before treating them as verified. See `docs/technical-audit.md` for the findings and `docs/architecture.md` for planned next stages.

## License

See `LICENSE` for the upstream license. Changes in this branch do not imply endorsement by ExpertOption or the upstream API authors.
