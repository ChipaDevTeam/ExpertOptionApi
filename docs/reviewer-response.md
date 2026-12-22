# Point-by-point response to repository review feedback

## Scope and review-comment limitation

No verbatim reviewer comments were available. The response below addresses the ten review requirements supplied in the task; it does **not** invent or quote reviewer comments. PR #1 is open with the conflict resolved. On final PR head `0e4ffcc`, Python 3.10/3.12 and Gemini text connectivity passed; Android CI again failed while downloading dependencies due to HTTP 429 from Maven Central.

The review-fix code was committed as `9f938ba8cbc6e344a2f3c67d4cf8790026d50307`, and the first T2 slice as `c93b7a9470a403b925656b0f430d90a245632294`; both remain in the feature-branch history. The vision slice is `c39218c0770acc7ad52d11b2a9bc2b0401c6a52c`, workflow correction `fec7c6d0d2f53b21ac68c4c5bf3767ed6467a862`, merge commit `cc93155ff1016af6d183fbd040dea96bea04d6ad`, and latest CI-validated code/report head `0e4ffccd24b61a2bfde9ef54ad4e25701ee10e7c`. This subsequent documentation-only revision changes no runtime code. The merge preserved master’s redesigned `docs/index.html` and restored the feature branch’s documentation links. PR #1 targets `master` and remains unmerged; no force-push occurred.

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

**Tests and results.** Python source-contract/regression tests are included in the full local suite (**86 passed**). On the actual PR final head, Python 3.10 and 3.12 each passed 86 tests in [run 51035525324](https://github.com/lucijk60-cmd/EO2/actions/runs/51035525324). The Android CI build was attempted in [run 51035525413](https://github.com/lucijk60-cmd/EO2/actions/runs/51035525413), but Gradle dependency downloads again received HTTP 429 from Maven Central before JVM tests or APK assembly could complete.

**Limitations.** No Android device/emulator is available. Permission prompts, MediaProjection consent/revocation, callback ordering, resize, process death, overlay lifecycle, and stop/restart remain unverified on hardware. The failed dependency downloads mean no Android APK or Kotlin/JVM test result is available. Screen capture is explicitly experimental and does not infer chart readability or instrument identity; the app must stay at `WAIT` until chart recognition and matching are validated.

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

**Evidence and tests.** The official [Gemini API Interactions overview](https://ai.google.dev/gemini-api/docs/interactions-overview) documents Python `google-genai` 2.3.0+ support; Google's [model catalog](https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite) lists `gemini-3.5-flash-lite` as a stable multimodal model. Focused provider/Actions tests: **12 passed**; chart-vision tests: **7 passed**; combined focused run: **19 passed**; local full suite: **86 passed**. Final-head PR workflow [51035525324](https://github.com/lucijk60-cmd/EO2/actions/runs/51035525324) passed Python 3.10 and 3.12 (86 tests each) and the secret-scoped, fixed-prompt, text-only Gemini connectivity request. Its log says the request succeeded while suppressing response content. No chart image was sent.

**Limitations.** Initial push run [51030295865](https://github.com/lucijk60-cmd/EO2/actions/runs/51030295865) failed before creating jobs due to malformed workflow YAML; commit `fec7c6d` corrected it. The later PR smoke job confirms text-only Gemini connectivity for that GitHub Actions run only. No screenshot was submitted; no visual-analysis result, prediction accuracy, or calibration is established. The Actions secret is not available to Android at runtime. Android needs a separately hosted, authenticated backend with a protected runtime secret store before it can use Gemini vision.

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

**Limitations.** PR #1 has a clean merge base but check state `UNSTABLE` because final-head Android workflow [51035525413](https://github.com/lucijk60-cmd/EO2/actions/runs/51035525413) failed on Maven Central HTTP 429. Python 3.10, Python 3.12, and secret-scoped Gemini text smoke checks passed in [51035525324](https://github.com/lucijk60-cmd/EO2/actions/runs/51035525324). Earlier runs [Python 50655019625](https://github.com/lucijk60-cmd/EO2/actions/runs/50655019625) and [Android 50655019618](https://github.com/lucijk60-cmd/EO2/actions/runs/50655019618) belong to commit `87d3408` and do **not** verify these changes.

## 8. Real-device test or explicit experimental status

**Problem.** MediaProjection behavior cannot be declared complete without hardware testing.

**Files changed.** `docs/android-capture.md`, `README.md`, `android/app/src/test/java/com/lucijk60/expertassistant/CaptureLifecycleTest.java`.

**Fix.** Document screen capture as experimental and list untested permission, revocation, resize, callback, lifecycle, overlay, and process-restart scenarios. Add JVM test source for deterministic permission/session logic.

**Tests and results.** No Android hardware/emulator or `adb` is available. Final-head GitHub Android workflow [51035525413](https://github.com/lucijk60-cmd/EO2/actions/runs/51035525413) reached Gradle dependency resolution but was blocked by HTTP 429 responses; Kotlin/JVM tests and APK assembly did not complete.

**Limitations.** No real device test or successful Android build result is available. Capture does not validate or interpret chart pixels; all uncertain observations must remain `WAIT`.

## 9. Credential-pattern review of Git history

**Problem.** Historical credential-like content must be reviewed without disclosing or reusing secrets.

**Files changed.** No historical files or Git history were rewritten. The credential scan was read-only and values were redacted.

**Fix/evidence.** A heuristic scan covered 122 reachable blob versions and found token/password-shaped assignment candidates in historical baseline commit `24f539cc75e067921dde38ac2333d29ce04213ed`, in `ExpertOptionAPI/api/prebuild/bot/aligator.py`, `ExpertOptionAPI/api/prebuild/bot/rsi.py`, `docs/index.html`, `test1.py`, and `test2.py`. No candidate values were printed or reused. Current-working-tree scan returned no matches for the common patterns scanned.

**Tests and results.** Read-only redacted history/current-tree checks completed. Dedicated Gitleaks/TruffleHog binaries were unavailable.

**Limitations.** These are heuristic candidates, not verified live credentials, and the scan is not exhaustive. The owner should revoke/rotate any associated live credential if confirmed. History was preserved; no rewrite was performed.

## 10. Actual final verification and remaining actions

**Baseline at exact HEAD `9f938ba8cbc6e344a2f3c67d4cf8790026d50307`.** `.venv/bin/python -m pytest -q` (Python 3.12.3): **66 passed**; `.venv/bin/python -m compileall -q signal_assistant tests ExpertOptionAPI`: passed; `.venv/bin/python -m build --sdist`: passed; archive metadata and both package directories verified. A direct `setup.py --name --version` command could not run because local Python has no `setuptools`; package identity was verified from generated `PKG-INFO` instead.

**Final PR head `0e4ffcc`.** Local full suite: **86 passed**; focused feed/bridge tests: **24 passed**; focused Gemini/provider and Actions-contract tests: **12 passed**; chart-vision tests: **7 passed** (combined focused run: **19 passed**); compileall, source-distribution inclusion, `git diff --check`, and corrected-workflow PyYAML parsing: passed. Actual PR Python 3.10/3.12 Actions each passed **86 tests**, source distribution builds passed, and the live text-only Gemini smoke request succeeded in [run 51035525324](https://github.com/lucijk60-cmd/EO2/actions/runs/51035525324). Android CI [run 51035525413](https://github.com/lucijk60-cmd/EO2/actions/runs/51035525413) failed at dependency download with HTTP 429; no APK or Android test result.

**Not executed.** Gemini image request or chart screenshot submission, Python 3.10 locally, successful Android build/JVM tests, real Android device test, Jekyll build/deployment, or Docker build. The text-only Gemini request did run and succeeded in GitHub Actions.

**PR limitation.** PR #1 is open at https://github.com/lucijk60-cmd/EO2/pull/1, targeting `master`, with the `docs/index.html` conflict resolved by feature-branch merge commit `cc93155`. Final report head is `0e4ffcc`; the PR remains unmerged and check state is `UNSTABLE` because Android CI is blocked by external dependency rate limiting. Python CI and live text-only Gemini connectivity passed. No merge to master or force-push was performed.

## Ticket T2 — first implementation slice

**Problem.** The feed parser coerced Boolean prices and fractional JSON timestamps, did not enforce candle interval alignment, and needed explicit error-path regression coverage. Bridge market-data responses could mark stale/incomplete snapshots as ordinary HTTP 200/`ok` responses.

**Files changed.** `signal_assistant/market_feed.py`, `signal_assistant/bridge.py`, `tests/test_market_feed.py`, `tests/test_bridge.py`, `docs/market-data-provider.md`.

**Fix.** Timestamp inputs are restricted to integer values or digit-only strings; Boolean/fractional/off-interval/future timestamps and duplicate starts are rejected. Boolean/non-finite/non-positive prices are rejected while valid decimal prices remain supported. Both market-data and analyze routes return HTTP 503 for stale/incomplete snapshots; analyze returns explicit `WAIT` and null confidence.

**Tests and results.** Focused feed/bridge suite: **24 passed**; current full Python suite: **86 passed**. Regression coverage includes malformed JSON, oversized response, timeout/URL errors, non-2xx, invalid OHLC and explicit WAIT/null-confidence on bridge feed exceptions. Tests use fixtures/fakes; no live market-data request was made.

**Limitations.** This validates parsing and fail-closed transport behavior only. Coinbase spot is not proven equivalent to ExpertOption/OTC quotes, and no 30-minute prediction, calibrated confidence, accuracy, or profitability is enabled or established. Python 3.10 passed remotely, but Android validation remains blocked by Maven dependency HTTP 429.

## Source notes retained during review

- Google AI for Developers, **Interactions API overview**: https://ai.google.dev/gemini-api/docs/interactions-overview — standard Python SDK support from `google-genai` 2.3.0+.
- Google Cloud, **Interactions API developer guide**: https://docs.cloud.google.com/gemini/platform/models/capabilities/interactions/developer-guide — currently presents a 3.4.0+ install instruction; re-verify for Cloud-specific workflows.
- Android Developers, **Notification runtime permission**: https://developer.android.com/develop/ui/views/notifications/notification-permission — Android 13+ notification-permission behavior.
- Android Developers, **Media projection**: https://developer.android.com/media/grow/media-projection — user consent, projection lifecycle, and resize-related implementation guidance.
- Google AI for Developers, **Image understanding**: https://ai.google.dev/gemini-api/docs/image-understanding — inline image input and supported formats.
- Google AI for Developers, **Structured outputs**: https://ai.google.dev/gemini-api/docs/structured-output — JSON-schema response formatting and application-side semantic validation.

## Follow-on chart-vision slice — pushed backend prototype, not integrated

**Problem.** The capture client and loopback bridge still omit pixels, while no safe Android-facing hosted backend exists. Sending a whole screen directly from the app would expose the API key or disclose unrelated screen content.

**Files changed.** `signal_assistant/chart_vision.py`, `tests/test_chart_vision.py`, `docs/gemini-provider.md`, `docs/testing-report.md`, this response document, and the merged `docs/index.html` documentation navigation/status description.

**Fix implemented.** Added a backend-only `GeminiVisionProvider` requiring explicit `user_consented=True`, PNG/JPEG bytes up to 1.5 MB, server-side `GEMINI_API_KEY` and `GEMINI_MODEL`, inline Interactions API image input, `store=false`, strict local schema validation, bounded candlestick-pattern/visible-indicator/visual-issue vocabularies, and redacted provider failures. The output describes only model-reported visible historical observations; there is no future signal or confidence field. `visual_quality_gate_passed` is only a local crop-quality heuristic, not proof of prediction readiness.

**Tests and results.** Seven mocked chart-vision tests; combined chart vision + Gemini/provider + Actions-contract run: **19 passed**. Full local Python suite: **86 passed**. On the actual PR, Python 3.10/3.12 each passed 86 tests and the text-only Gemini request succeeded. HTMLParser/local rendered-Markdown link validation, compileall, `git diff --check`, and source-distribution inclusion checks passed.

**Remaining limitations.** No actual chart screenshot was submitted; the model response is mocked in tests. The adapter is not wired into the Android capture client, bridge, or signal engine. There is no authenticated HTTPS backend, protected runtime secret store, user-facing consent flow, or rate limiting. `visual_quality_gate_passed` is an unvalidated quality heuristic, not accuracy or prediction validation. Screen capture remains experimental; no 30-second signal or calibrated confidence is enabled.
