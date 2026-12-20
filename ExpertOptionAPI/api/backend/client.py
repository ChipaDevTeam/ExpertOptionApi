"""Network client intentionally disabled in the signal-only project.

The upstream implementation used undocumented broker WebSocket endpoints.
It is not needed by the offline analysis package and must not be used to access
an account or collect broker traffic.
"""


class WebSocketClient:
    """Compatibility name whose operations fail without creating a socket."""

    def __init__(self, *args, **kwargs):
        raise RuntimeError("Broker networking is disabled; no WebSocket is created.")

    @staticmethod
    def _disabled(*args, **kwargs):
        raise RuntimeError("Broker networking is disabled; no WebSocket is created.")

    connect = _disabled
    reconnect = _disabled
    run_forever = _disabled
    send = _disabled
    on_message = _disabled
    on_open = _disabled
    on_close = _disabled
    on_error = _disabled
    handle_action = _disabled
