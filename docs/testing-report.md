# Testing report

## Verified in the local sandbox

At the latest run, the offline Python suite completed with **45 passed**. `compileall` completed for `signal_assistant`, `tests`, and `ExpertOptionAPI`. A Python source distribution built successfully with `python -m build --sdist`, and `git diff --check` reported no whitespace errors.

Coverage includes SMA, EMA, RSI, MACD, Bollinger Bands, stochastic, ATR, ADX, support/resistance, trend, doji/engulfing patterns, multi-timeframe trend agreement, price-action swing structure, signal WAIT gates, uncalibrated confidence, required ATR risk context, high-volatility WAIT, non-finite data rejection, SQLite journaling and documented outcomes, missing Gemini configuration, and fail-closed legacy order/network entry points.

Feed and bridge tests use deterministic fake responses; the automated suite makes no external network calls. Coverage now also asserts numeric Unix-second query parameters and documented timeframe granularities, rejects mismatched HTTP `Host` headers on both GET and POST, and verifies that a mocked directional candidate is canonicalized to `WAIT` with `confidence_score: null`, feed-sourced metadata, no supporting indicators, and unknown trend/risk fields. A separate read-only smoke test fetched 35 fresh, complete `BTC-USD` one-minute Coinbase public candles, then exercised `/healthz`, `/v1/market-data`, and `/v1/analyze`; the analysis response was `WAIT` and reported `pixels_received: false`. After the final hardening changes, a second local-only smoke test using a deterministic fake feed verified canonical `WAIT`, metadata-only behavior, and rejection of mismatched GET/POST `Host` headers, without another external feed request. No Gemini request was made. Coinbase spot is not an ExpertOption quote and is not used to evaluate trading outcomes.

## Android verification status

Local Android build could not be run: the sandbox has Java 21 but no `gradle`, `sdkmanager`, `ANDROID_HOME`, or `ANDROID_SDK_ROOT`. The pushed implementation commit `db758ef` passed the [Python tests workflow](https://github.com/lucijk60-cmd/EO2/actions/runs/50654493963) on Python 3.10 and 3.12, including tests, compile checks, and source-distribution build. Its [Android build workflow](https://github.com/lucijk60-cmd/EO2/actions/runs/50654493972) passed JVM tests and debug APK assembly and uploaded artifact `EO2-debug-apk-db758ef2f7f97f89771985965b3ed1f8940a6bf7` (workflow retention: 14 days). This is a CI debug build, not a signed release APK. Both runs emitted non-blocking GitHub Actions runtime/deprecation warnings.

No Android device/emulator test has verified MediaProjection consent, foreground notification controls, revocation cleanup, loopback networking, overlay permission, process death, or stop/restart behavior. The only Android unit test currently covers the basic frame dimension/buffer gate. That gate does not detect charts, candles, asset names, timeframes, payout, or market direction. The Android UI intentionally remains at WAIT.

## Not yet tested or implemented

Computer vision and image recognition are not implemented. Multi-timeframe calculations are a standalone helper and are not yet wired into the signal engine or Android app. Coinbase candles are not mapped to ExpertOption instruments and do not establish broker-price equivalence. The signal journal has no verified outcome feed, backtester, forward/demo evaluation service, dashboard, or error-analysis UI. Confidence is intentionally `None` until calibration with documented historical testing is available.
