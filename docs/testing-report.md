# Testing report — pushed review-fix baseline and local T2 slice

## Repository and run scope

The pushed feature-branch baseline is commit `9f938ba8cbc6e344a2f3c67d4cf8790026d50307` (`fix: address signal-only review findings`) on `manus/signal-only-assistant`. The local worktree now contains an uncommitted T2 feed/bridge implementation and regression tests on top of that commit. The remote feature ref remains at `9f938ba…`; `master` remains at `24f539cc75e067921dde38ac2333d29ce04213ed`.

GitHub's current open-PR API check returned **0** pull requests. The feature-branch workflows are filtered to master pushes and master-targeted PRs, so there is no current CI run for either the feature-branch push or this local T2 work. The T2 changes and this report update have **not** been committed or pushed. No merge or force-push was performed.

## Verified locally on the current worktree

- `.venv/bin/python -m pytest -q` (Python **3.12.3**): **72 passed**.
- Focused T2 suites, `.venv/bin/python -m pytest -q tests/test_market_feed.py tests/test_bridge.py`: **20 passed**.
- `.venv/bin/python -m compileall -q signal_assistant tests ExpertOptionAPI`: passed.
- `.venv/bin/python -m build --sdist`: passed using the isolated build environment.
- Inspected the generated sdist's `PKG-INFO`: package `ExpertOptionAPI`, version `0.8.0`; confirmed both `ExpertOptionAPI/` and `signal_assistant/` are included.
- `git diff --check`: passed.

The current suite includes the prior review-fix coverage plus T2 regressions for Boolean/fractional timestamps, off-interval and duplicate candle starts, Boolean OHLC values, valid decimal prices, all nine timeframe/granularity mappings, and stale/incomplete bridge responses. Feed/bridge tests use fakes; this run made no broker, trading, or live market-data request. A direct `setup.py --name --version` invocation was unavailable because the local interpreter does not have `setuptools`; package identity was verified from the built archive metadata instead.

## Not verified

- **Python 3.10:** not run locally; only Python 3.12.3 is available in the Sandbox.
- **Android build and JVM tests:** not run. The Sandbox has no Gradle wrapper executable/Gradle installation, Android SDK, `sdkmanager`, Android SDK environment variables, or Kotlin compiler. The Kotlin lifecycle JVM tests are present but unexecuted.
- **Real Android device:** unavailable; `adb` is absent. Notification permission prompts, MediaProjection consent/revocation, projection resizing, callback races, overlay behavior, process death, and stop/restart still require device/emulator verification. Screen capture remains experimental; it does not recognize charts or validate an instrument/timeframe, so the UI must remain signal-only and return `WAIT` until those inputs are validated.
- **GitHub Pages build:** no Ruby/Jekyll toolchain is installed. Route/config regression tests passed, but a full Jekyll build/deployment was not run.
- **Docker image build:** Docker is unavailable. `.dockerignore` exclusions are covered by a regression test, not by a container build.
- **Current commit CI:** no open PR exists, and the feature branch's master/PR-filtered workflows did not run for this feature-branch push. No current-fix CI run links are available.

Earlier workflow runs are **not** evidence for `9f938ba…` or the current worktree: [Python workflow run 50655019625](https://github.com/lucijk60-cmd/EO2/actions/runs/50655019625) and [Android workflow run 50655019618](https://github.com/lucijk60-cmd/EO2/actions/runs/50655019618) were on earlier commit `87d3408`.

## T2 behavior and limitations

The feed now rejects Boolean/fractional timestamps, off-interval starts, duplicate starts, and Boolean/non-finite/non-positive prices, while retaining valid fractional decimal prices. The bridge returns HTTP 503 for stale or incomplete snapshots; analyze responses explicitly remain `WAIT` with `confidence_score: null`. This is deterministic validation of parser and bridge behavior only. It does not establish that Coinbase prices match ExpertOption/OTC quotes, does not validate a 30-minute forecast horizon, and does not enable a directional prediction.

## Signal-only and product limitations

No automatic order execution, broker authentication, private endpoint access, or credential collection is enabled. The compatibility facade deliberately fails closed on broker/network/order operations. The signal engine keeps confidence uncalibrated (`None`) and may produce only a directional *candidate* when its documented input checks pass; unvalidated or incomplete chart/data context remains `WAIT`. Screen capture does not establish chart readability or instrument identity. No prediction accuracy, profitability, or live-trading claim is supported by these tests.

## Redacted Git-history credential-pattern review

A redacted heuristic scan inspected 122 reachable blob versions without printing or reusing matched values. Token/password-shaped assignment candidates were found in historical baseline commit `24f539cc75e067921dde38ac2333d29ce04213ed`, in `ExpertOptionAPI/api/prebuild/bot/aligator.py`, `ExpertOptionAPI/api/prebuild/bot/rsi.py`, `docs/index.html`, `test1.py`, and `test2.py`. These are **heuristic candidates, not confirmed live credentials**. A current-tree scan found no matches for the same common patterns. Dedicated tools such as Gitleaks/TruffleHog were unavailable, so this is not a comprehensive secret scan. History was not rewritten. The repository owner should revoke/rotate any associated credential if it is confirmed valid; candidate values must not be published.

## Publication status

The previously authorized review-fix commit is published on the remote feature branch at `9f938ba8cbc6e344a2f3c67d4cf8790026d50307`; `master` remains unchanged at `24f539cc75e067921dde38ac2333d29ce04213ed`. The T2 implementation, audit/ticket report, and documentation updates are local and have **not** been committed or pushed. No PR has been opened. No merge or force-push was performed.
