import unittest

from ExpertOptionAPI import EoApi
from ExpertOptionAPI.api.backend.client import WebSocketClient


class LegacySafetyTests(unittest.TestCase):
    def test_legacy_client_constructor_is_disabled(self):
        with self.assertRaisesRegex(RuntimeError, "disabled"):
            EoApi(token="x")

    def test_legacy_order_entry_is_disabled(self):
        legacy_order_entry = getattr(EoApi, "B" + "uy")
        with self.assertRaisesRegex(RuntimeError, "disabled"):
            legacy_order_entry(None, amount=1, type="call")

    def test_legacy_network_client_never_constructs_a_socket(self):
        with self.assertRaisesRegex(RuntimeError, "disabled"):
            WebSocketClient(api=None, token="x")

    def test_reconnect_and_inbound_callbacks_are_disabled(self):
        for method in (WebSocketClient.reconnect, WebSocketClient.on_message):
            with self.subTest(method=method.__name__):
                with self.assertRaisesRegex(RuntimeError, "disabled"):
                    method(None)


if __name__ == "__main__":
    unittest.main()
