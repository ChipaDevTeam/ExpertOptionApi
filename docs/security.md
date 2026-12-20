# Security and safety notes

## Enforced project boundaries

- SIGNAL-ONLY: there is no order-execution feature in the new Python package or Android scaffold.
- Legacy unofficial ExpertOption connection and order entry are fail-closed stubs. They must not be used to log in, access private endpoints, or retrieve broker data.
- Android screen capture is initiated only after the operating system's MediaProjection consent flow. It runs in a foreground service and has app/notification stop paths plus Android revocation cleanup.
- Captured frames are used only for an in-memory size/buffer check, then closed; the code does not write image files or upload frames. There is no chart recognition yet, so capture cannot produce a chart-based signal.
- Confidence remains unset until historical calibration is implemented and verified.
- Gemini is optional and is given structured signal fields only, not screenshots or account data. Keep its API key in environment/secret storage.

## Credential handling

Do not commit `.env`, tokens, passwords, broker sessions, private keys, or screenshots. `.gitignore` excludes local secret files and generated artifacts; `.env.example` contains only empty placeholders. A source scan of the current working tree was performed for credential-like literal assignments without displaying matched values; no matches were reported by that scan. This is not a substitute for GitHub secret scanning or a complete entropy-based scanner.

The earlier audit found token-like credential literals in the public repository. If they were genuine, revoke/rotate them immediately. Removing a value from the current branch does not remove it from public Git history; use provider revocation and Git-history rewrite only with care and coordinated maintainer review.

## Known limitations

- No verified Android APK or on-device permission/revocation/overlay tests are available yet.
- Frame quality validation checks dimensions and buffer availability only; it does not identify the chart, asset, timeframe, candles, or payout.
- The current assistant does not access live or historical broker data and cannot evaluate outcomes by itself.
- The legacy package contains upstream protocol-related source retained for auditability; its public entry points have been disabled in this branch, but old history may still contain sensitive material.

See [technical audit](technical-audit.md) for findings and [installation guide](installation.md) for build limitations.
