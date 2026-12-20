# Testing report

## Verified in the local sandbox

At the latest run, the offline Python suite completed with **31 passed**. `compileall` completed for `signal_assistant`, `tests`, and the retained legacy package. A Python source distribution built successfully with `python -m build --sdist`.

Coverage includes SMA, EMA, RSI, MACD, Bollinger Bands, stochastic, ATR, ADX, support/resistance, trend, doji/engulfing patterns, multi-timeframe trend agreement, price-action swing structure, signal WAIT gates, uncalibrated confidence, required ATR risk context, high-volatility WAIT, non-finite data rejection, SQLite journaling and documented outcomes, missing Gemini configuration, and fail-closed legacy order/network entry points.

Gemini tests deliberately exercise only missing-key and missing-model configuration paths. No Gemini request or other external market-data request was made. No real market feed, outcome backtest, or performance dashboard exists.

## Android verification status

Local Android build could not be run: the sandbox has Java 21 but no `gradle`, `sdkmanager`, `ANDROID_HOME`, or `ANDROID_SDK_ROOT`. A GitHub Actions workflow now attempts Android JVM unit tests and debug assembly using JDK 17, Gradle 8.9, and SDK 35; its result is not known until the workflow runs in GitHub.

No APK is claimed or attached. No Android device/emulator test has verified MediaProjection consent, foreground notification controls, revocation cleanup, overlay permission, process death, or stop/restart behavior. The only Android unit test currently covers the basic frame dimension/buffer gate. That gate does not detect charts, candles, asset names, timeframes, payout, or market direction. The Android UI intentionally remains at WAIT.

## Not yet tested or implemented

Computer vision and image recognition are not implemented. Multi-timeframe calculations are a standalone helper and are not yet wired into the signal engine or Android app. The signal journal has no verified subsequent price feed, backtester, forward/demo evaluation service, dashboard, or error-analysis UI. Confidence is intentionally `None` until calibration with documented historical testing is available.
