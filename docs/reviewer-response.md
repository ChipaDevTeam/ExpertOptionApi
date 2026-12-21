# Point-by-point response to repository review feedback

## Scope and review-comment limitation

No pull request was returned by the GitHub PR check, and no verbatim reviewer comments were available. The response below addresses the ten review requirements supplied in the task; it does **not** invent or quote reviewer comments. Because there is no current PR, current-fix PR CI links do not exist.

The prior review-fix code was committed as `9f938ba8cbc6e344a2f3c67d4cf8790026d50307` (`fix: address signal-only review findings`) and pushed to `manus/signal-only-assistant`. The remote feature ref remains at that SHA; `master` remains at `24f539cc75e067921dde38ac2333d29ce04213ed`. The T2 implementation, this response-document update, and related local reports are uncommitted changes atop that baseline. No PR exists, and no merge or force-push to `master` was performed.

## 1. Preserve `ExpertOptionAPI` compatibility and separate the signal-only assistant

**Problem.** The distribution identity/public facade must not be broken by the new assistant, while any broker-affecting entry points must remain safe under the signal-only requirement.

**Files changed.** `setup.py`, `ExpertOptionAPI/expert.py`, `tests/test_legacy_compatibility.py`, `README.md`.

**Fix.** Restored distribution name `ExpertOptionAPI` and version `0.8.0`; package both the original `ExpertOptionAPI` namespace and the separate `signal_assistant` package; preserve tested legacy method signatures and safe utility behavior. Broker/network/order entry points fail closed rather than connecting or placing trades.

**Tests and results.** The pushed review-fix baseline suite had 66 passed; the current local suite has 72 passed. Source-distribution build passed; archive `PKG-INFO` confirms `ExpertOptionAPI` version `0.8.0`, and archive inspection confirmed both package namespaces.

**Limitations.** This preserves the public import/signature compatibility surface, not live broker functionality. That functionality is intentionally not enabled or tested.

## 2. Android permission and screen-capture lifecycle races

**Problem.** Notification-permission ordering and capture-session setup/callback/resize/teardown races require guards and deterministic ownership.

**Files changed.** `android/app/src/main/java/com/lucijk60/expertassistant/MainActivity.kt`, `ProjectionService.kt`, `CaptureState.kt`, `android/app/src/test/java/com/lucijk60/expertassistant/CaptureLifecycleTest.kt`, `docs/android-capture.md`, `tests/test_android_ci_contracts.py`.

**Fix.** Request notification permission on Android 13+ before starting capture consent; recheck permission in the service; serialize UI state mutation on the main thread; associate projection resources and callbacks with a session identity; reject stale callback/bridge completions; handle resize and teardown idempotently; add JVM coverage for permission policy/session ownership.

**Tests and results.** Python source-contract/regression tests are included in the final suite (66 passed). Kotlin/JVM tests and Android build were **not run** because Gradle, Android SDK, and Kotlin compiler are unavailable in the Sandbox.

**Limitations.** No Android device/emulator is available. Permission prompts, MediaProjection consent/revocation, callback ordering, resize, process death, overlay lifecycle, and stop/restart remain unverified on hardware. Screen capture is explicitly experimental and does not infer chart readability or instrument identity; the app must stay at `WAIT` until chart recognition and matching are validated.

## 3. ATR, numeric validation, and NaN/overflow handling

**Problem.** Boolean/non-finite inputs and intermediate arithmetic overflow could corrupt indicators or permit invalid signal evaluation.

**Files changed.** `signal_assistant/indicators.py`, `signal_assistant/engine.py`, `tests/test_signal_engine.py`.

**Fix.** Validate indicator periods and finite numeric inputs; reject Booleans as numeric periods/prices/config; guard arithmetic results against non-finite output; validate ATR/candle context; convert oversized thresholds safely; return `WAIT` for invalid observation inputs and raise `ValueError` for invalid engine configuration.

**Tests and results.** Added ATR period, extreme finite range, NaN, Boolean price, oversized threshold and signal-gate regressions. Final Python suite: 66 passed.

**Limitations.** These tests verify local calculations and gates, not the accuracy of market data or signal profitability. Confidence remains uncalibrated and unavailable.

## 4. SQLite lifecycle, journal paths, and Docker exclusions

**Problem.** Journal connections and database paths need deterministic handling; local database files and sidecars must not enter Docker contexts.

**Files changed.** `signal_assistant/journal.py`, `.dockerignore`, `tests/test_journal_lifecycle.py`.

**Fix.** Resolve the selected journal path to an absolute path at initialization, use explicit transaction/connection cleanup, and exclude SQLite database files and sidecars plus local secret/build artifacts in `.dockerignore` without excluding tests.

**Tests and results.** Lifecycle, absolute-path and ignore-pattern regression tests are in the final suite: 66 passed.

**Limitations.** No Docker engine is available, so a real image/context build was not run.

## 5. `google-genai` minimum version

**Problem.** The SDK minimum must match the Interactions API contract used by the provider.

**Files changed.** `setup.py`, `docs/gemini-provider.md`, `tests/test_journal_provider.py`.

**Fix.** Set the optional dependency to `google-genai>=2.3.0,<4` for the standard Python Interactions API call used here. The provider uses a mocked contract test; no live Gemini request is made.

**Evidence and tests.** The official [Gemini API Interactions overview](https://ai.google.dev/gemini-api/docs/interactions-overview) states that Python `google-genai` 2.3.0+ supports the standard Interactions API. The [Google Cloud Interactions developer guide](https://docs.cloud.google.com/gemini/platform/models/capabilities/interactions/developer-guide) currently shows a 3.4.0+ installation instruction; before using its newer/specialized Cloud workflows, re-check that guide and raise the package floor if needed. Final Python suite: 66 passed.

**Limitations.** No live key or network request was used; specialized Vertex/Cloud capabilities are not claimed.

## 6. GitHub Pages Markdown links and rendering

**Problem.** Markdown/relative links must render as valid GitHub Pages routes.

**Files changed.** `_config.yml`, `.github/workflows/static.yml`, `index.html`, `docs/index.html`, `docs/test.html`, `tests/test_pages_routes.py`.

**Fix.** Configure Kramdown and relative Markdown links, build the Pages artifact through Jekyll, deploy only from `master`, and make landing-page routes target generated `.html` pages.

**Tests and results.** Configuration/route regression tests passed as part of the 66-test Python suite.

**Limitations.** Ruby/Jekyll are absent in the Sandbox, so no actual Jekyll artifact or Pages deployment was produced.

## 7. Restrict CI to `master` pushes and pull requests

**Problem.** Python/Android validation workflows should run only on the intended master push and PR events.

**Files changed.** `.github/workflows/python-app.yml`, `.github/workflows/android-build.yml`, `.github/workflows/static.yml`, `tests/test_android_ci_contracts.py`.

**Fix.** Restrict Python and Android workflows to `master` pushes and pull requests targeting `master`; limit Pages publication to `master` pushes.

**Tests and results.** CI-contract regression tests passed within the 66-test suite.

**Limitations.** There is no current PR, so no current-fix run links can be supplied. Earlier runs [Python 50655019625](https://github.com/lucijk60-cmd/EO2/actions/runs/50655019625) and [Android 50655019618](https://github.com/lucijk60-cmd/EO2/actions/runs/50655019618) belong to commit `87d3408` before the local changes and do **not** verify them. Python 3.10 matrix CI and Android CI must run on a PR containing these changes.

## 8. Real-device test or explicit experimental status

**Problem.** MediaProjection behavior cannot be declared complete without hardware testing.

**Files changed.** `docs/android-capture.md`, `README.md`, `android/app/src/test/java/com/lucijk60/expertassistant/CaptureLifecycleTest.java`.

**Fix.** Document screen capture as experimental and list untested permission, revocation, resize, callback, lifecycle, overlay, and process-restart scenarios. Add JVM test source for deterministic permission/session logic.

**Tests and results.** Environment inspection found no Android hardware/emulator, `adb`, Gradle, or Android SDK. Python static-source tests passed; Kotlin test not executed.

**Limitations.** No real device test or Android build result is available. Capture does not validate or interpret chart pixels; all uncertain observations must remain `WAIT`.

## 9. Credential-pattern review of Git history

**Problem.** Historical credential-like content must be reviewed without disclosing or reusing secrets.

**Files changed.** No historical files or Git history were rewritten. The credential scan was read-only and values were redacted.

**Fix/evidence.** A heuristic scan covered 122 reachable blob versions and found token/password-shaped assignment candidates in historical baseline commit `24f539cc75e067921dde38ac2333d29ce04213ed`, in `ExpertOptionAPI/api/prebuild/bot/aligator.py`, `ExpertOptionAPI/api/prebuild/bot/rsi.py`, `docs/index.html`, `test1.py`, and `test2.py`. No candidate values were printed or reused. Current-working-tree scan returned no matches for the common patterns scanned.

**Tests and results.** Read-only redacted history/current-tree checks completed. Dedicated Gitleaks/TruffleHog binaries were unavailable.

**Limitations.** These are heuristic candidates, not verified live credentials, and the scan is not exhaustive. The owner should revoke/rotate any associated live credential if confirmed. History was preserved; no rewrite was performed.

## 10. Actual final verification and remaining actions

**Executed at exact HEAD `9f938ba8cbc6e344a2f3c67d4cf8790026d50307`.** `.venv/bin/python -m pytest -q` (Python 3.12.3): **66 passed**; `.venv/bin/python -m compileall -q signal_assistant tests ExpertOptionAPI`: passed; `.venv/bin/python -m build --sdist`: passed; archive metadata and both package directories verified; `git diff --check`: passed. A direct `setup.py --name --version` command could not run because local Python has no `setuptools`; package identity was verified from the generated `PKG-INFO` instead.
**Baseline at exact HEAD `9f938ba8cbc6e344a2f3c67d4cf8790026d50307`.** `.venv/bin/python -m pytest -q` (Python 3.12.3): **66 passed**; `.venv/bin/python -m compileall -q signal_assistant tests ExpertOptionAPI`: passed; `.venv/bin/python -m build --sdist`: passed; archive metadata and both package directories verified. A direct `setup.py --name --version` command could not run because local Python has no `setuptools`; package identity was verified from generated `PKG-INFO` instead.

**Current local T2 worktree (uncommitted).** Full Python suite: **72 passed**; focused feed/bridge tests: **20 passed**; compileall, sdist build/archive metadata and package-content inspection, and `git diff --check`: passed.

**Not executed.** Python 3.10 locally, Android build/JVM tests, real Android device test, Jekyll build/deployment, Docker build, and CI for these current local changes.

**PR limitation.** A current GitHub API check returned zero open PRs, so there is no verbatim reviewer-comment list and no current PR CI to link. The feature branch is published, but no PR has been opened. Opening a PR requires separate authorization; this work did not push new changes, merge, or force-push.

## Ticket T2 — first implementation slice

**Problem.** The feed parser coerced Boolean prices and fractional JSON timestamps and did not enforce candle interval alignment. Bridge market-data responses could mark stale/incomplete snapshots as ordinary HTTP 200/`ok` responses.

**Files changed.** `signal_assistant/market_feed.py`, `signal_assistant/bridge.py`, `tests/test_market_feed.py`, `tests/test_bridge.py`, `docs/market-data-provider.md`.

**Fix.** Timestamp inputs are restricted to integer values or digit-only strings; Boolean/fractional/off-interval/future timestamps and duplicate starts are rejected. Boolean/non-finite/non-positive prices are rejected while valid decimal prices remain supported. Both market-data and analyze routes return HTTP 503 for stale/incomplete snapshots; analyze returns explicit `WAIT` and null confidence.

**Tests and results.** Focused feed/bridge suite: **20 passed**; full Python suite on the current worktree: **72 passed**. Tests use fixtures/fakes and no live data call was made.

**Limitations.** This validates parsing and fail-closed transport behavior only. Coinbase spot is not proven equivalent to ExpertOption/OTC quotes, and no 30-minute prediction, calibrated confidence, accuracy, or profitability is enabled or established. Python 3.10 and remote CI remain unverified.

## Source notes retained during review

- Google AI for Developers, **Interactions API overview**: https://ai.google.dev/gemini-api/docs/interactions-overview — standard Python SDK support from `google-genai` 2.3.0+.
- Google Cloud, **Interactions API developer guide**: https://docs.cloud.google.com/gemini/platform/models/capabilities/interactions/developer-guide — currently presents a 3.4.0+ install instruction; re-verify for Cloud-specific workflows.
- Android Developers, **Notification runtime permission**: https://developer.android.com/develop/ui/views/notifications/notification-permission — Android 13+ notification-permission behavior.
- Android Developers, **Media projection**: https://developer.android.com/media/grow/media-projection — user consent, projection lifecycle, and resize-related implementation guidance.
