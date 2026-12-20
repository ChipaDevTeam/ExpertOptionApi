# Installation guide

## Python analysis on Linux, macOS, Windows, or Termux

The current analysis core uses only the Python standard library. Python 3.10+ is required; tests use pytest.

```sh
git clone https://github.com/lucijk60-cmd/EO2.git
cd EO2
python -m venv .venv
. .venv/bin/activate  # On Windows: .venv\\Scripts\\activate
python -m pip install --upgrade pip
python -m pip install -e ".[test]"
python -m pytest -q
```

### Termux

Install Python and Git in Termux, then follow the same Python commands:

```sh
pkg update
pkg install python git
git clone https://github.com/lucijk60-cmd/EO2.git
cd EO2
python -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[test]"
python -m pytest -q
```

Termux runs the Python analysis and offline tests; with internet access it can also run the optional read-only Coinbase public candle feed below. It does **not** provide the Android app's MediaProjection foreground service, floating overlay, or chart recognition. Do not enter broker passwords, session tokens, or API keys into repository files.

### Read-only Coinbase feed and local Android bridge

The Python feed uses Coinbase Advanced Trade's public REST candle endpoint; it needs internet access but no API key. It supports explicit Coinbase spot products and timeframes only. It is not an ExpertOption quote, OTC feed, or real-time tick stream. In a running Termux session on the same phone, start the bridge and leave it running:

```sh
python -m signal_assistant.bridge --product-id BTC-USD --timeframe 1m
```

Change `BTC-USD` only to a product actually supported by Coinbase and select one of `1m`, `5m`, `15m`, `30m`, `1h`, `2h`, `4h`, `6h`, or `1d`. The service binds only to `127.0.0.1:8765`; `/healthz` checks the local server and `/v1/market-data` returns the latest completed candles plus freshness/completeness notes. Missing buckets are not filled in. Do not bind it to `0.0.0.0` or expose it to a LAN.

When the Android app has an active user-approved MediaProjection session, it polls the bridge at most once per minute. It sends frame dimensions and a timestamp only—not pixels or screenshots. The bridge currently always returns `WAIT` because chart recognition and asset/timeframe matching have not been implemented. If Termux is not running the bridge or the feed is unavailable, Android stays at `WAIT`.

## Optional Gemini explanations

Install the optional SDK and set both the key and a model enabled for your Google project in your shell or secret manager; do not commit either value:

```sh
python -m pip install -e ".[gemini]"
export GEMINI_API_KEY="your-key"
export GEMINI_MODEL="your-enabled-model"
```

See [Gemini provider notes](gemini-provider.md) for what data is sent. No network call is made by the offline test suite.

## Android app scaffold

Use Android Studio with JDK 17 and Android SDK Platform 35 / Build Tools 35.0.0. Open the repository's `android/` directory, sync Gradle, then run the `app` debug configuration or execute:

```sh
gradle -p android testDebugUnitTest assembleDebug
```

The repository currently has no Gradle wrapper. GitHub Actions installs Gradle 8.9 and SDK 35 and runs the JVM unit tests plus debug assembly. A local Android SDK/device is unavailable in this environment, so bridge networking, MediaProjection consent, revocation, overlay permission, and lifecycle behavior still require real-device verification.

The app requests screen-capture permission using Android's system dialog. The user can stop capture from the app or persistent foreground notification; Android revocation also ends capture. Frames are inspected in memory and closed; no screenshot is stored or uploaded. Android permits cleartext networking only to `127.0.0.1` for the Python bridge; all other cleartext traffic remains disabled. The current Android code does not recognize chart elements and intentionally remains at WAIT.
