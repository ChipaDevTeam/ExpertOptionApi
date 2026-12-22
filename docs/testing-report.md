# Testing report — T2, Gemini connectivity, and chart-vision slice

## Repository and authorization status

The feature-branch baseline is `c93b7a9470a403b925656b0f430d90a245632294` on `manus/signal-only-assistant`. The implementation was committed as `c39218c0770acc7ad52d11b2a9bc2b0401c6a52c`; a workflow-YAML correction was committed as `fec7c6d0d2f53b21ac68c4c5bf3767ed6467a862`. Both are pushed to the existing branch. [PR #1](https://github.com/lucijk60-cmd/EO2/pull/1) targets `master` and is open, but GitHub reports it `DIRTY` due to a `docs/index.html` conflict with remote `master` at `7bacbe0190cc9a9cda61aa87ec5acfbd8f960fc1` (the independent change authored by `Ppf_online`). This work did not modify that master change or merge into master; no force-push was performed.

The Python and Android CI workflows are configured for `master` pushes and PRs targeting `master`. Workflow source-contract tests and local PyYAML parsing pass after the YAML correction. GitHub has not reported PR checks for PR #1; the merge conflict remains unresolved.

## Verified locally

- `.venv/bin/python -m pytest -q` (Python **3.12.3**): **86 passed**.
- Focused T2 market-feed/bridge suite: **24 passed**.
- Focused chart vision + Gemini/provider + Actions contract command: **19 passed**, including **7 chart-vision tests**.
- `.venv/bin/python -m compileall -q signal_assistant tests ExpertOptionAPI`: passed.
- `.venv/bin/python -m build --sdist --outdir /tmp/eo2-chart-vision-final`: passed. Inspected archive includes both package namespaces, `signal_assistant/chart_vision.py`, `signal_assistant/gemini_smoke.py`, and `tests/test_chart_vision.py`.
- `git diff --check`: passed.

The vision tests use a tiny PNG fixture and a mocked SDK response; they validate consent/type/size checks, request shape, strict parsing, insufficient-evidence gating and exception redaction. **No chart screenshot was sent to Gemini and no actual visual analysis result was produced.** Existing Gemini text tests are also mocked. No broker or order request was made.

## Gemini connectivity and secret status

`GEMINI_API_KEY` is read only by Python backend code. The Actions job injects `${{ secrets.GEMINI_API_KEY }}` only into its dedicated secret-check and fixed-prompt smoke steps, requests `store=false`, and suppresses the response and raw errors. The secret was checked for presence in this Sandbox and is absent; its value was not read or printed.

**Live Gemini connectivity remains unverified.** Push run [51030295865](https://github.com/lucijk60-cmd/EO2/actions/runs/51030295865) on commit `c39218c` failed before creating any jobs; its check suite contained zero check runs and GitHub reported a workflow-file issue. The invalid plain YAML scalar was corrected in `fec7c6d`, and local YAML parsing now passes. GitHub still reports no PR checks for PR #1 while its merge conflict is unresolved. Thus neither the smoke job nor any live Gemini request has run. A successful mocked test is not evidence of connectivity.

## Chart-vision slice: implemented boundary vs. not implemented

Added `signal_assistant/chart_vision.py`, a backend-only `GeminiVisionProvider` that accepts explicit consent, PNG/JPEG bytes up to 1.5 MB, calls the Interactions API with inline image data and `store=false`, and validates a strict response schema for chart presence, candle readability/count, visible historical trend, and bounded pattern/indicator/visual-issue labels. Its schema deliberately has no future signal or confidence field. `visual_quality_gate_passed` is only a conservative crop-quality gate, not a validated measure of vision accuracy or prediction readiness.

The new adapter is **not** connected to the Android bridge, screen-capture pixels, signal engine, or any hosted service. There is no authenticated HTTPS backend, protected runtime secret store, request authentication/rate limiting, or user-facing consent UI. Do not send screenshots until consent and data-handling terms have been reviewed; Google's documentation notes free-tier submitted content may be used to improve products, and `store=false` is not a substitute for that review. No real chart image has been transmitted.

## Remaining verification and product limits

- **Python 3.10:** not run locally; only Python 3.12.3 is available.
- **Android build/JVM tests/device:** not run; Gradle, Android SDK, Kotlin compiler, `adb`, and a device/emulator are unavailable. Screen capture remains experimental and currently discards frame pixels; Android still sends metadata only to a loopback bridge.
- **GitHub Actions:** no PR checks have run for PR #1. The only run on the initial pushed commit is the failed pre-job run above; no Gemini call occurred. Local PyYAML parsing passes after the correction; `actionlint`, Ruby, and `yq` remain unavailable, and local parsing does not prove GitHub executed the workflow.
- **Pages/Docker:** Jekyll and Docker builds were not run; route/config and ignore-pattern tests remain local evidence only.
- **Prediction:** there is no validated 30-second data source or calibrated confidence. No ExpertOption prediction capability, predictive accuracy, profitability, or real chart-vision performance is claimed. Signal-only mode remains in force; unknown or insufficient evidence must remain `WAIT` with confidence `null`.

Earlier runs [Python 50655019625](https://github.com/lucijk60-cmd/EO2/actions/runs/50655019625) and [Android 50655019618](https://github.com/lucijk60-cmd/EO2/actions/runs/50655019618) belong to earlier commit `87d3408` and do **not** verify the current changes.
