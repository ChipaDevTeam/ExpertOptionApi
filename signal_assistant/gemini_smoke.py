"""Safe, text-only Gemini connectivity smoke check for a protected backend runner."""
from __future__ import annotations

import sys

from .providers import GeminiProvider, ProviderNotConfigured


def _safe_error_category(error: Exception) -> str:
    status_code = getattr(error, "status_code", None)
    if isinstance(status_code, int) and not isinstance(status_code, bool) and 400 <= status_code <= 599:
        return f"HTTP {status_code}"
    return type(error).__name__


def main() -> int:
    provider = GeminiProvider()
    try:
        provider.check_connectivity()
    except ProviderNotConfigured as error:
        print(f"Gemini connectivity check not configured: {error}", file=sys.stderr)
        return 2
    except Exception as error:
        print(
            f"Gemini connectivity failed ({_safe_error_category(error)}); provider details were redacted.",
            file=sys.stderr,
        )
        return 1

    print("Gemini connectivity succeeded; fixed text-only request, response content suppressed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
