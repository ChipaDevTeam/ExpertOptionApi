"""Deprecated ExpertOption client entry points, intentionally disabled.

This repository is now signal-only. The old unofficial client relied on
undocumented broker protocols and is retained only as a named, fail-closed
compatibility surface. No account, token, socket, or order action is supported.
"""


_DISABLED = "Legacy broker access is disabled; use only the local signal-analysis package."


class EoApi:
    """Fail-closed placeholder for imports of the former unofficial client."""

    def __init__(self, *args, **kwargs):
        raise RuntimeError(_DISABLED)

    @staticmethod
    def _disabled(*args, **kwargs):
        raise RuntimeError(_DISABLED)

    connect = _disabled
    reconnect = _disabled
    send_websocket_request = _disabled
    Buy = _disabled
    Profile = _disabled
    GetCandles = _disabled
    GetCandlesHistory = _disabled
    GetSingleCandles = _disabled
    GetMultipleCandlesFromNow = _disabled
    SetDemo = _disabled
