# Testing report — current local review fixes

## Repository and run scope

These results cover the current, uncommitted working-tree changes on `manus/signal-only-assistant`, based on commit `87d3408461b19446cac7e7090aea66d7d3ce1432`. They are local Sandbox results; the changes have not been committed or pushed, and no pull request currently exists. Therefore no CI run can verify this exact working tree.

## Verified locally

- `.venv/bin/python -m pytest -q` using Python **3.12.3**: **66 passed**.
- `python3.12 -m compileall -q signal_assistant tests ExpertOptionAPI`: passed.
- `python3.12 -m build --sdist`: passed.
- `python3.12 setup.py --name --version`: `ExpertOptionAPI`, `0.8.0`.
- Inspected the built source archive and confirmed it contains both the `ExpertOptionAPI` and `signal_assistant` packages.
- `git diff --check`: passed.

The suite includes regression coverage for the legacy package identity/API signatures and fail-closed behavior; indicator and ATR validation; NaN, Boolean and overflow-sensitive inputs; signal `WAIT` guards; SQLite connection/path behavior; Gemini client-call shape; Android source permission/session contracts; Jekyll/Pages route configuration; and CI branch filters. Gemini and feed-related tests use fakes/mocks; this run did not make broker, trading, or Gemini API calls.

## Not verified for these current changes

- **Python 3.10:** not run locally; only Python 3.12.3 is available in the Sandbox.
- **Android build and JVM tests:** not run. The Sandbox has no Gradle wrapper executable/Gradle installation, Android SDK, `sdkmanager`, Android SDK environment variables, or Kotlin compiler. The new Kotlin lifecycle JVM tests are present but unexecuted.
- **Real Android device:** unavailable; only the Sandbox environment is listed and `adb` is absent. Notification permission prompts, MediaProjection consent/revocation, projection resizing, callback races, overlay behavior, process death, and stop/restart still require device/emulator verification. Screen capture remains experimental; it does not recognize charts or validate an instrument/timeframe, so the UI must remain signal-only and return `WAIT` until those inputs are validated.
- **GitHub Pages build:** no Ruby/Jekyll toolchain is installed. Route/config regression tests passed, but a full Jekyll build/deployment was not run.
- **Docker image build:** Docker is unavailable. `.dockerignore` exclusions are covered by a regression test, not by a container build.
- **Current PR CI:** GitHub API returned zero pull requests. The current changes have no PR URL or associated current-fix run links.

Earlier workflow runs are **not** evidence for this working tree: [Python workflow run 50655019625](https://github.com/lucijk60-cmd/EO2/actions/runs/50655019625) and [Android workflow run 50655019618](https://github.com/lucijk60-cmd/EO2/actions/runs/50655019618) were on the earlier commit `87d3408`, before these local modifications. They must not be represented as tests of the current fixes.

## Signal-only and product limitations

No automatic order execution, broker authentication, private endpoint access, or credential collection is added. The compatibility facade deliberately fails closed on broker/network/order operations. The signal engine keeps confidence uncalibrated (`None`) and only emits a directional candidate when its documented input checks pass; unvalidated or incomplete chart/data context remains `WAIT`. Screen capture does not itself establish chart readability or instrument identity. Coinbase/public-market data is not established as equivalent to ExpertOption quotes.

## Redacted Git-history credential-pattern review

A redacted heuristic scan inspected 122 reachable blob versions without printing or reusing matched values. Token/password-shaped assignment candidates were found in historical baseline commit `24f539cc75e067921dde38ac2333d29ce04213ed`, in `ExpertOptionAPI/api/prebuild/bot/aligator.py`, `ExpertOptionAPI/api/prebuild/bot/rsi.py`, `docs/index.html`, `test1.py`, and `test2.py`. These are **heuristic candidates, not confirmed live credentials**. A current-working-tree scan found no matches for the same common patterns. Dedicated tools such as Gitleaks/TruffleHog were unavailable, so this is not a comprehensive secret scan. History was not rewritten. The repository owner should revoke/rotate any associated credential if it is confirmed valid; do not publish the candidate values.

## Change publication status

The local branch is `manus/signal-only-assistant`; local changes remain uncommitted/unpushed. Remote feature ref remains at `87d3408461b19446cac7e7090aea66d7d3ce1432`; `master` remains at `24f539cc75e067921dde38ac2333d29ce04213ed`. No merge or force-push was performed.