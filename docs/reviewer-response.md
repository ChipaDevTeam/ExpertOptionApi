# Point-by-point response to repository review feedback

## Scope and review-comment limitation

No verbatim reviewer comments were available. The response below addresses the ten review requirements supplied in the task; it does **not** invent or quote reviewer comments. PR #1 is now open, but GitHub reports no PR checks yet because the branch has a merge conflict; current-fix CI links therefore remain unavailable.

The review-fix code was committed as `9f938ba8cbc6e344a2f3c67d4cf8790026d50307`, and the first T2 slice was committed as `c93b7a9470a403b925656b0f430d90a245632294`; both are on `manus/signal-only-assistant`. The current slice is `c39218c0770acc7ad52d11b2a9bc2b0401c6a52c` with workflow-YAML repair `fec7c6d0d2f53b21ac68c4c5bf3767ed6467a862`, pushed to the same branch. [PR #1](https://github.com/lucijk60-cmd/EO2/pull/1) targets `master`. Remote `master` has advanced independently to `7bacbe0190cc9a9cda61aa87ec5acfbd8f960fc1`; `docs/index.html` conflicts with its independent change. No merge into master or force-push occurred.

## 1. Preserve `ExpertOptionAPI` compatibility and separate the signal-only assistant

**Problem.** The distribution identity/public facade must not be broken by the new assistant, while any broker-affecting entry points must remain safe under the signal-only requirement.

**Files changed.** `setup.py`, `ExpertOptionAPI/expert.py`, `tests/test_legacy_compatibility.py`, `README.md`.

**Fix.** Restored distribution name `ExpertOptionAPI` and version `0.8.0`; package both the original `ExpertOptionAPI` namespace and the separate `signal_assistant` package; preserve tested legacy method signatures and safe utility behavior. Broker/network/order entry points fail closed rather than connecting or placing trades.

**Tests and results.** The pushed review-fix baseline suite had 66 passed; the current local suite has **86 passed**. Source-distribution build passed; archive `PKG-INFO` confirms `ExpertOptionAPI` version `0.8.0`, and archive inspection confirmed both package namespaces.

**Limitations.** This preserves the public import/signature compatibility surface, not live broker functionality. That functionality is intentionally not enabled or tested.

## 2. Android permission and screen-capture lifecycle races

**Problem.** Notification-permission ordering and capture-session setup/callback/resize/teardown races require guards and deterministic ownership.

**Files changed.** `android/app/src/main/java/com/lucijk60/expertassistant/MainActivity.kt`, `ProjectionService.kt`, `CaptureState.kt`, `android/app/src/test/java/com/lucijk60/expertassistant/CaptureLifecycleTest.kt`, `docs/android-capture.md`, `tests/test_android_ci_contracts.py`.

**Fix.** Request notification permission on Android 13+ before starting capture consent; recheck permission in the service; serialize UI state mutation on the main thread; associate projection resources and callbacks with a session identity; reject stale callback/bridge completions; handle resize and teardown idempotently; add JVM coverage for permission policy/session ownership.

**Tests and results.** Python source-contract/regression tests are included in the current full suite (**86 passed**). Kotlin/JVM tests and Android build were **not run** because Gradle, Android SDK, and Kotlin compiler are unavailable in the Sandbox.

**Limitations.** No Android device/emulator is available. Permission prompts, MediaProjection consent/revocation, callback ordering, resize, process death, overlay lifecycle, and stop/restart remain unverified on hardware. Screen capture is explicitly experimental and does not infer chart readability or instrument identity; the app must stay at `WAIT` until chart recognition and matching are validated.

## 3. ATR, numeric validation, and NaN/overflow handling

**Problem.** Boolean/non-finite inputs and intermediate arithmetic overflow could corrupt indicators or permit invalid signal evaluation.

**Files changed.** `signal_assistant/indicators.py`, `signal_assistant/engine.py`, `tests/test_signal_engine.py`.

**Fix.** Validate indicator periods and finite numeric inputs; reject Booleans as numeric periods/prices/config; guard arithmetic results against non-finite output; validate ATR/candle context; convert oversized thresholds safely; return `WAIT` for invalid observation inputs and raise `ValueError` for invalid engine configuration.

**Tests and results.** Added ATR period, extreme finite range, NaN, Boolean price, oversized threshold and signal-gate regressions. Current full Python suite: **86 passed**.

**Limitations.** These tests verify local calculations and gates, not the accuracy of market data or signal profitability. Confidence remains uncalibrated and unavailable.

## 4. SQLite lifecycle, journal paths, and Docker exclusions

**Problem.** Journal connections and database paths need deterministic handling; local database files and sidecars must not enter Docker contexts.

**Files changed.** `signal_assistant/journal.py`, `.dockerignore`, `tests/test_journal_lifecycle.py`.

**Fix.** Resolve the selected journal path to an absolute path at initialization, use explicit transaction/connection cleanup, and exclude SQLite database files and sidecars plus local secret/build artifacts in `.dockerignore` without excluding tests.

**Tests and results.** Lifecycle, absolute-path and ignore-pattern regression tests are in the current full suite: **86 passed**.

**Limitations.** No Docker engine is available, so a real image/context build was not run.

## 5. `google-genai` minimum version

**Problem.** The SDK minimum must match the Interactions API contract used by the provider.

**Files changed.** `setup.py`, `signal_assistant/providers.py`, `signal_assistant/gemini_smoke.py`, `signal_assistant/chart_vision.py`, `.github/workflows/python-app.yml`, `docs/gemini-provider.md`, `tests/test_journal_provider.py`, `tests/test_chart_vision.py`, `tests/test_android_ci_contracts.py`.

**Fix.** Set the optional dependency to `google-genai>=2.3.0,<4`. Add a Python-only smoke check using a fixed text prompt and `store=false`; Actions injects `secrets.GEMINI_API_KEY` only into the smoke steps and never prints the key or response, nor passes the key to Android. Add a separate consent-gated backend image adapter with a strict visual-observation schema; it does not produce a future signal or confidence and is not connected to Android.

**Evidence and tests.** The official [Gemini API Interactions overview](https://ai.google.dev/gemini-api/docs/interactions-overview) documents Python `google-genai` 2.3.0+ support; Google's [model catalog](https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite) lists `gemini-3.5-flash-lite` as a stable multimodal model. Focused provider/Actions tests: **12 passed**; chart-vision tests: **7 passed**; combined focused run: **19 passed**; current full suite: **86 passed**. Tests mock Gemini; no live API request or chart-image submission was made.

**Limitations.** Initial push run [51030295865](https://github.com/lucijk60-cmd/EO2/actions/runs/51030295865) failed before creating jobs due to a malformed workflow YAML scalar; that scalar was corrected in commit `fec7c6d` and local PyYAML parsing now passes. PR #1 still has no checks because the branch is `DIRTY` from the `docs/index.html` conflict. Live API connectivity is unverified; no chart screenshot was uploaded. The Actions secret is not available to Android at runtime. Android needs a separately hosted, authenticated backend with a protected runtime secret store before it can use Gemini vision.

## 6. GitHub Pages Markdown links and rendering

**Problem.** Markdown/relative links must render as valid GitHub Pages routes.

**Files changed.** `_config.yml`, `.github/workflows/static.yml`, `index.html`, `docs/index.html`, `docs/test.html`, `tests/test_pages_routes.py`.

**Fix.** Configure Kramdown and relative Markdown links, build the Pages artifact through Jekyll, deploy only from `master`, and make landing-page routes target generated `.html` pages.

**Tests and results.** Configuration/route regression tests passed as part of the current 86-test Python suite.

**Limitations.** Ruby/Jekyll are absent in the Sandbox, so no actual Jekyll artifact or Pages deployment was produced.

## 7. Restrict CI to `master` pushes and pull requests

**Problem.** Python/Android validation workflows should run only on the intended master push and PR events.

**Files changed.** `.github/workflows/python-app.yml`, `.github/workflows/android-build.yml`, `.github/workflows/static.yml`, `tests/test_android_ci_contracts.py`.

**Fix.** Restrict Python and Android workflows to `master` pushes and pull requests targeting `master`; limit Pages publication to `master` pushes.

**Tests and results.** CI-contract regression tests passed within the current 86-test suite.

**Limitations.** PR #1 is open but `DIRTY` due to the unrelated master change in `docs/index.html`; GitHub currently reports no PR checks. The sole new run [51030295865](https://github.com/lucijk60-cmd/EO2/actions/runs/51030295865) failed before any job/check ran, so it is not test evidence and did not call Gemini. Earlier runs [Python 50655019625](https://github.com/lucijk60-cmd/EO2/actions/runs/50655019625) and [Android 50655019618](https://github.com/lucijk60-cmd/EO2/actions/runs/50655019618) belong to commit `87d3408` and do **not** verify these changes. Python 3.10 matrix CI, Android CI, and the secret-scoped Gemini smoke test remain unverified.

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

**Baseline at exact HEAD `9f938ba8cbc6e344a2f3c67d4cf8790026d50307`.** `.venv/bin/python -m pytest -q` (Python 3.12.3): **66 passed**; `.venv/bin/python -m compileall -q signal_assistant tests ExpertOptionAPI`: passed; `.venv/bin/python -m build --sdist`: passed; archive metadata and both package directories verified. A direct `setup.py --name --version` command could not run because local Python has no `setuptools`; package identity was verified from generated `PKG-INFO` instead.

**Current pushed branch head `fec7c6d` and PR #1.** Full Python suite: **86 passed**; focused feed/bridge tests: **24 passed**; focused Gemini/provider and Actions-contract tests: **12 passed**; chart-vision tests: **7 passed** (combined vision/Gemini/Actions focused run: **19 passed**); compileall, sdist build/package inclusion, `git diff --check`, and local PyYAML parsing of the corrected workflow: passed. The sdist contains `signal_assistant/chart_vision.py` and `tests/test_chart_vision.py`.

**Not executed.** Live Gemini text or image request, submission of any chart screenshot, GitHub PR checks (the initial push run failed pre-job), Python 3.10 locally, Android build/JVM tests, real Android device test, Jekyll build/deployment, or Docker build.

**PR limitation.** PR #1 is open at https://github.com/lucijk60-cmd/EO2/pull/1, targeting `master`; GitHub reports mergeability `DIRTY` due to `docs/index.html`. No merge into master or force-push was performed. No PR checks have run, so no passing remote CI or live Gemini connectivity result is available.

## Ticket T2 — first implementation slice

**Problem.** The feed parser coerced Boolean prices and fractional JSON timestamps, did not enforce candle interval alignment, and needed explicit error-path regression coverage. Bridge market-data responses could mark stale/incomplete snapshots as ordinary HTTP 200/`ok` responses.

**Files changed.** `signal_assistant/market_feed.py`, `signal_assistant/bridge.py`, `tests/test_market_feed.py`, `tests/test_bridge.py`, `docs/market-data-provider.md`.

**Fix.** Timestamp inputs are restricted to integer values or digit-only strings; Boolean/fractional/off-interval/future timestamps and duplicate starts are rejected. Boolean/non-finite/non-positive prices are rejected while valid decimal prices remain supported. Both market-data and analyze routes return HTTP 503 for stale/incomplete snapshots; analyze returns explicit `WAIT` and null confidence.

**Tests and results.** Focused feed/bridge suite: **24 passed**; current full Python suite: **86 passed**. Regression coverage includes malformed JSON, oversized response, timeout/URL errors, non-2xx, invalid OHLC and explicit WAIT/null-confidence on bridge feed exceptions. Tests use fixtures/fakes; no live market-data request was made.

**Limitations.** This validates parsing and fail-closed transport behavior only. Coinbase spot is not proven equivalent to ExpertOption/OTC quotes, and no 30-minute prediction, calibrated confidence, accuracy, or profitability is enabled or established. Python 3.10 and remote CI remain unverified.

## Source notes retained during review

- Google AI for Developers, **Interactions API overview**: https://ai.google.dev/gemini-api/docs/interactions-overview — standard Python SDK support from `google-genai` 2.3.0+.
- Google Cloud, **Interactions API developer guide**: https://docs.cloud.google.com/gemini/platform/models/capabilities/interactions/developer-guide — currently presents a 3.4.0+ install instruction; re-verify for Cloud-specific workflows.
- Android Developers, **Notification runtime permission**: https://developer.android.com/develop/ui/views/notifications/notification-permission — Android 13+ notification-permission behavior.
- Android Developers, **Media projection**: https://developer.android.com/media/grow/media-projection — user consent, projection lifecycle, and resize-related implementation guidance.
- Google AI for Developers, **Image understanding**: https://ai.google.dev/gemini-api/docs/image-understanding — inline image input and supported formats.
- Google AI for Developers, **Structured outputs**: https://ai.google.dev/gemini-api/docs/structured-output — JSON-schema response formatting and application-side semantic validation.

## Follow-on chart-vision slice — implemented locally, not integrated

**Problem.** The capture client and loopback bridge still omit pixels, while no safe Android-facing hosted backend exists. Sending a whole screen directly from the app would expose the API key or disclose unrelated screen content.

**Files changed.** `signal_assistant/chart_vision.py`, `tests/test_chart_vision.py`, `docs/gemini-provider.md`, `docs/testing-report.md`, and this response document.

**Fix implemented.** Added a backend-only `GeminiVisionProvider` requiring explicit `user_consented=True`, PNG/JPEG bytes up to 1.5 MB, server-side `GEMINI_API_KEY` and `GEMINI_MODEL`, inline Interactions API image input, `store=false`, strict local schema validation, bounded candlestick-pattern/visible-indicator/visual-issue vocabularies, and redacted provider failures. The output describes only model-reported visible historical observations; there is no future signal or confidence field. `visual_quality_gate_passed` is only a local crop-quality heuristic, not proof of prediction readiness.

**Tests and results.** Seven mocked chart-vision tests; combined chart vision + Gemini/provider + Actions-contract run: **19 passed**. Full local Python suite: **86 passed**. Compileall, `git diff --check`, and sdist inclusion checks passed.

**Remaining limitations.** No actual chart screenshot was submitted; the model response is mocked in tests. The adapter is not wired into the Android capture client, bridge, or signal engine. There is no authenticated HTTPS backend, protected runtime secret store, user-facing consent flow, or rate limiting. `visual_quality_gate_passed` is an unvalidated quality heuristic, not accuracy or prediction validation. Screen capture remains experimental; no 30-second signal or calibrated confidence is enabled.
