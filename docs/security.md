# Security and safety notes

## Enforced project boundaries

- SIGNAL-ONLY: there is no order-execution feature in the new Python package or Android scaffold.
- Legacy unofficial ExpertOption connection and order entry are fail-closed stubs. They must not be used to log in, access private endpoints, or retrieve broker data.
- Android screen capture is initiated only after the operating system's MediaProjection consent flow. It runs in a foreground service and has app/notification stop paths plus Android revocation cleanup.
- Captured frames are used only for an in-memory size/buffer check, then closed; the Android-to-Python bridge sends dimensions and a timestamp only, never pixels or screenshot bytes. There is no chart recognition yet, so capture cannot produce a chart-based signal.
- The Python HTTP bridge binds exclusively to `127.0.0.1`; Android's network security config permits cleartext only to that loopback IP. Routes require an exact `Host` match for the loopback address and listening port, mitigating DNS-rebinding requests. The bridge accepts a strict metadata-only schema, limits request size, and forces a canonical `WAIT` response with no confidence or directional evidence. It must not be rebound to a LAN interface.
- Coinbase Advanced Trade public candles are fetched by Python over verified HTTPS without API keys. They are Coinbase spot prices, not ExpertOption quotes, OTC prices, or a broker-authorized feed; the source identity is retained in every snapshot.
- Confidence remains unset until historical calibration is implemented and verified.
- Gemini is optional and is given structured signal fields only, not screenshots or account data. Keep its API key in environment/secret storage.

## Credential handling

Do not commit `.env`, tokens, passwords, broker sessions, private keys, or screenshots. `.gitignore` excludes local secret files and generated artifacts; `.env.example` contains only empty placeholders. A source scan of the current working tree was performed for credential-like literal assignments without displaying matched values; no matches were reported by that scan. This is not a substitute for GitHub secret scanning or a complete entropy-based scanner.

The earlier audit found token-like credential literals in the public repository. If they were genuine, revoke/rotate them immediately. Removing a value from the current branch does not remove it from public Git history; use provider revocation and Git-history rewrite only with care and coordinated maintainer review.

## Known limitations

- The Android bridge/network and capture lifecycle have not been tested on a physical device; CI compilation and JVM tests alone do not verify Android loopback behavior.
- Frame quality validation checks dimensions and buffer availability only; it does not identify the chart, asset, timeframe, candles, or payout.
- The public market feed is REST candle polling, not a tick-level stream, and is not live or historical ExpertOption broker data; it cannot evaluate outcomes by itself.
- The legacy package contains upstream protocol-related source retained for auditability; its public entry points have been disabled in this branch, but old history may still contain sensitive material.

See [technical audit](technical-audit.md) for findings and [installation guide](installation.md) for build limitations.
