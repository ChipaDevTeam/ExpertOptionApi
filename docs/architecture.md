# Signal-only Android assistant architecture

## Product boundary

The application observes a chart only after the user grants Android `MediaProjection` permission for the current capture session. It reports `BUY/CALL`, `SELL/PUT`, or `WAIT` as analysis output. It never submits an order, clicks the ExpertOption interface, stores an ExpertOption password, reuses an authentication session, or depends on undocumented private endpoints.

Every signal is a suggestion for a human to review. A signal without a supported asset, timeframe, readable chart, fresh observation, and validated analysis is `WAIT`. Confidence remains unavailable until it is calibrated against a documented, independently evaluated dataset; the application must not invent confidence percentages.

## Modules

| Module | Responsibility | Boundary |
|---|---|---|
| Android application | Consent screen, live analysis status, signal history, settings and logs | No order controls or credentials for ExpertOption |
| Screen capture service | Request and maintain one user-approved `MediaProjection` session; release it immediately on stop/revoke | Frames stay in memory and are closed; only dimensions and capture time may cross the local bridge |
| Chart frame analyzer | Check frame quality, locate candidate chart region, and extract only supported visual observations | Return `WAIT` when the chart is obscured, incomplete, stale, or not recognized |
| Public market-data adapter | Fetch latest closed Coinbase Advanced Trade spot candles for a configured product/timeframe | Read-only public source; not an ExpertOption quote, OTC feed, or tick stream |
| Local Python bridge | Serve health, public candles, and metadata-only analysis on `127.0.0.1:8765` | Loopback only; rejects screenshots and non-metadata request fields; output is forced to `WAIT` |
| Technical analysis engine | Calculate indicators and combine validated observations | Pure functions, deterministic tests, no network or trade side effects |
| AI provider interface | Optional explanation/analysis provider, initially Gemini when configured by the user | No secret in source; no call without an explicit configured key and user opt-in |
| Signal service | Apply quality, uncertainty, conflict, and risk gates; create a timestamped signal record | Strict output allowlist: `CALL`, `PUT`, `WAIT` only |
| Local journal | Store signals, analysis inputs, explanations, and later human-entered outcomes | Local storage by default; no account credentials or screen recording |
| Performance view | Show reviewed journal outcomes and evaluation rules | No unsupported accuracy or profit claims |

## Data flow

1. The user starts analysis and accepts Android's system capture dialog. The app creates a foreground service and shows a persistent stop control.
2. **Current:** the service inspects only frame dimensions and buffer availability in memory, then closes each frame. It does not save or upload screenshots. No pixel-level chart analyzer exists yet.
3. **Implemented:** after capture consent, Android may send only `capture_active`, frame dimensions, and a timestamp to the same-device Python process at `127.0.0.1:8765`, no more than once per minute. The Python service fetches an explicitly configured Coinbase public spot snapshot; this is not a broker quote.
4. **Implemented, conservative:** the bridge can return the public candle snapshot and analysis metadata, but it hard-forces `WAIT` because chart pixels are not sent or recognized. Stale or incomplete feed data remains marked unusable; gaps are not interpolated.
5. **Planned:** once chart extraction is implemented and validated, the analyzer may emit validated observations or a reason-coded `WAIT`; it must never guess missing prices, asset names, timeframe, or payout.
6. **Planned:** technical indicators and the optional AI provider may receive only explicitly allowed structured observations. The signal gate should prefer `WAIT` for low-quality, stale, contradictory, or high-risk inputs.
7. **Current:** the Python journal stores local signal records and requires a documented evaluation rule before accepting an outcome. A performance dashboard and verified ExpertOption outcome feed are not implemented.
8. **Current code path:** service stop, permission revocation, and service destruction release the projection, virtual display, image reader, bridge executor, and associated handler thread. Real-device lifecycle behavior remains unverified.

## Implementation sequence

1. Audit the existing code and remove active order paths, embedded credentials, insecure TLS settings, and import-time network side effects.
2. Add a pure Python analysis core with deterministic indicator and `WAIT`-gate tests. Keep it independent from the unofficial broker API.
3. Add the Android app shell, system consent flow, foreground capture lifecycle, stop/revoke behavior, and a signal-only overlay that defaults to `WAIT` until chart extraction is supported.
4. Add a chart-quality gate and only implement visual features that can be tested on a reviewed sample set. Do not claim OCR, candlestick recognition, or confidence calibration until validated.
5. Add an optional Gemini provider behind a narrow interface. User configuration and consent are required; keys stay out of the repository and logs.
6. Add local signal journaling, evaluation rules, and a performance dashboard. No outcomes are counted as verified without a defined rule and source data.
7. Add Python and Android tests, CI builds, installation documentation, security review, and a release checklist.

## Current constraints

The source repository is an unofficial Python ExpertOption client. The audit found automated order methods, token-like literals, disabled TLS verification, fragile message handling, and no Android application. This branch replaces broker entry points with fail-closed stubs. The sandbox has Java 21 and Python 3.12 but no Android SDK or Gradle, so an APK cannot be built locally here. An Android GitHub Actions workflow is configured; its result must be reported only after the remote workflow actually completes.

No Gemini API key or validated chart image dataset was supplied. AI calls remain optional and untested against the network. The implementation returns `WAIT` when visual data or ATR risk context cannot be validated.
