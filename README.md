# EO2 Signal Assistant

A signal-only analysis project for manually observing trading charts. The assistant does **not** place orders, click broker controls, log in to ExpertOption, or use private broker endpoints. A human remains responsible for every decision.

> **Status: experimental / incomplete.** The Python analysis and SQLite journal have offline tests. The Android app is an early scaffold: it can request Android `MediaProjection` consent and show an optional overlay, but chart/candlestick recognition, market-data ingestion, live signal generation from screenshots, performance dashboard, and a verified APK are not implemented. While capture is active, the Android UI stays at `WAIT`.

## Repository contents

- `signal_assistant/`: standard-library indicators, conservative signal gate, SQLite signal journal, and optional Gemini explanation adapter.
- `android/`: Kotlin/Jetpack Compose Android scaffold, user-consented capture service, and a `WAIT` overlay.
- `tests/`: offline Python tests.
- `docs/technical-audit.md`: Stage 1 repository/security audit.
- `docs/architecture.md`: staged architecture and safety boundaries.
- `docs/gemini-provider.md`: optional Gemini setup and data-handling notes.

Legacy ExpertOption API code is retained for auditability but network and order-entry paths are disabled. It is unofficial, unsupported, and must not be used to access accounts or private endpoints.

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

## Android setup and limitations

Open the `android/` directory in Android Studio with JDK 17 and Android SDK 35 installed, then build the `app` module. Grant screen-capture permission only through Android's system dialog. Capture runs in a foreground service, frames are inspected in memory and closed, and the user can stop the service from the app or its notification. Revoking capture permission ends the session. Overlay use separately requires the Android “Display over other apps” permission.

**The current frame-quality gate checks dimensions/buffer availability only; it does not recognize charts.** No screenshot is saved or uploaded. The overlay only displays `WAIT`; its design and lifecycle are still preliminary. This repository currently has no Gradle wrapper, and the local environment used for this work has no Android SDK, so no local APK build or device lifecycle test is claimed. GitHub Actions is configured to attempt an Android build and unit tests.

## Safety and limitations

- Output choices are `CALL`, `PUT`, or `WAIT`; uncertainty, stale/unreadable data, or conflicting evidence should lead to `WAIT`.
- Confidence is intentionally uncalibrated and shown as unavailable. No accuracy or profitability claims are made.
- A journal entry is not an outcome label. Performance statistics require an explicit evaluation rule and verified subsequent market data.
- There is no automated execution, broker authentication, screen upload, or live market-data integration.
- Signals are experimental analysis, not financial advice. Binary options and leveraged products can result in total loss.

## Development checks

```bash
python -m pytest -q
python -m compileall -q signal_assistant tests ExpertOptionAPI
```

Android build and JVM tests are exercised by `.github/workflows/android-build.yml`; see its run status before treating them as verified. See `docs/technical-audit.md` for the findings and `docs/architecture.md` for planned next stages.

## License

See `LICENSE` for the upstream license. Changes in this branch do not imply endorsement by ExpertOption or the upstream API authors.
