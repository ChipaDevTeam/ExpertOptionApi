import ast
from datetime import datetime
import inspect
from pathlib import Path
import unittest

from ExpertOptionAPI.expert import EoApi, _Utils, _api


ROOT = Path(__file__).resolve().parents[1]


class LegacyCompatibilityTests(unittest.TestCase):
    def test_distribution_name_and_both_packages_are_preserved(self):
        source = (ROOT / "setup.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        setup_call = next(node for node in ast.walk(tree) if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "setup")
        keywords = {item.arg: item.value for item in setup_call.keywords}
        self.assertEqual(ast.literal_eval(keywords["name"]), "ExpertOptionAPI")
        package_expression = ast.get_source_segment(source, keywords["packages"])
        self.assertIn("ExpertOptionAPI", package_expression)
        self.assertIn("signal_assistant", package_expression)

    def test_original_public_signatures_remain_importable(self):
        self.assertEqual(str(inspect.signature(EoApi)), "(token: 'str', server_region=None, *args, **kwargs)")
        self.assertEqual(list(inspect.signature(EoApi.Buy).parameters), ["self", "amount", "type", "assetid", "exptime", "isdemo", "strike_time"])
        self.assertTrue(hasattr(EoApi, "FixSizeOrderedDict"))
        self.assertTrue(hasattr(_Utils, "roundTimeToTimestamp"))
        self.assertTrue(hasattr(_api, "_profile"))

    def test_optional_gemini_extra_meets_verified_interactions_minimum(self):
        tree = ast.parse((ROOT / "setup.py").read_text(encoding="utf-8"))
        setup_call = next(node for node in ast.walk(tree) if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "setup")
        extras = ast.literal_eval(next(item.value for item in setup_call.keywords if item.arg == "extras_require"))
        self.assertEqual(extras["gemini"][0], "google-genai>=2.3.0,<4")

    def test_legacy_client_and_network_order_entry_points_fail_closed(self):
        with self.assertRaisesRegex(RuntimeError, "Legacy broker access is disabled"):
            EoApi("do-not-retain")
        with self.assertRaisesRegex(RuntimeError, "Legacy broker access is disabled"):
            _api("do-not-retain")
        instance = object.__new__(EoApi)
        entries = (
            (instance.Buy, ()), (instance.connect, ()), (instance.reconnect, ()),
            (instance.Profile, ()), (instance.GetCandles, (1,)),
            (instance.GetCandlesHistory, ()), (instance.GetSingleCandles, ()),
            (instance.GetMultipleCandlesFromNow, ()), (instance.SetDemo, ()),
            (instance.auto_ping, ()), (instance.send_websocket_request, ("action", {})),
            (instance.request_id, ()), (instance.ping, ()),
        )
        for method, args in entries:
            with self.subTest(method=method.__name__), self.assertRaisesRegex(RuntimeError, "Legacy broker access is disabled"):
                method(*args)

    def test_legacy_time_helpers_remain_functional_and_validate_intervals(self):
        helpers = _Utils()
        sample = datetime(2024, 1, 1, 0, 0, 31)
        nearest = helpers.roundTimeToTimestamp(sample, 60)
        floor = helpers.roundTimeToLastTimestamp(sample, 60)
        self.assertEqual(nearest - floor, 60)
        with self.assertRaises(ValueError):
            helpers.roundTimeToLastTimestamp(sample, 0)

    def test_bounded_ordered_dict_utility_is_safe_and_compatible(self):
        values = EoApi.FixSizeOrderedDict(max=2)
        values["first"] = 1
        values["second"] = 2
        values["third"] = 3
        self.assertEqual(list(values.items()), [("second", 2), ("third", 3)])


if __name__ == "__main__":
    unittest.main()
