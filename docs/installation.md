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

Termux supports only the offline Python analysis/tests here. It does **not** provide the Android app's MediaProjection foreground service, floating overlay, or chart recognition. Do not enter broker passwords, session tokens, or API keys into repository files.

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

The repository currently has no Gradle wrapper. GitHub Actions installs Gradle 8.9 and SDK 35 and attempts the JVM unit tests plus debug assembly. A local Android SDK/device was unavailable during the initial implementation, so the APK and real-device capture/permission lifecycle remain unverified until the CI run and device tests succeed.

The app requests screen-capture permission using Android's system dialog. The user can stop capture from the app or persistent foreground notification; Android revocation also ends capture. Frames are inspected in memory and closed; no screenshot is stored or uploaded. The current Android code does not recognize chart elements and intentionally remains at WAIT.
