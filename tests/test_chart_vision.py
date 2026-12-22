import base64
import json
import sys
import types
import unittest
from unittest.mock import Mock, patch

from signal_assistant.chart_vision import (
    GeminiVisionProvider,
    MAX_CHART_IMAGE_BYTES,
)
from signal_assistant.providers import ProviderNotConfigured


# A tiny valid PNG fixture for transport-contract tests; it is not chart data and
# no mocked model assessment below is presented as an actual vision result.
PNG_FIXTURE = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jLJ8AAAAASUVORK5CYII="
)


def visual_response(**overrides):
    payload = {
        "chart_detected": True,
        "candle_readability": "clear",
        "visible_candle_count": 14,
        "visible_trend": "up",
        "candlestick_patterns": ["bullish_engulfing"],
        "visible_indicators": ["rsi", "macd"],
        "visual_issues": ["chart_clipped"],
    }
    payload.update(overrides)
    return json.dumps(payload)


def mock_genai(response=None, error=None):
    interactions = types.SimpleNamespace(
        create=Mock(
            side_effect=error,
            return_value=types.SimpleNamespace(output_text=response or visual_response()),
        )
    )
    client = types.SimpleNamespace(interactions=interactions)
    genai = types.ModuleType("google.genai")
    genai.Client = Mock(return_value=client)
    google = types.ModuleType("google")
    google.genai = genai
    return google, genai, interactions


class GeminiVisionTests(unittest.TestCase):
    def setUp(self):
        self.provider = GeminiVisionProvider(api_key="test-only-key", model="gemini-3.5-flash-lite")

    def test_requires_explicit_user_consent_before_client_or_network(self):
        google, genai, interactions = mock_genai()
        with patch.dict(sys.modules, {"google": google, "google.genai": genai}):
            with self.assertRaises(PermissionError):
                self.provider.analyze_chart_crop(PNG_FIXTURE, "image/png", user_consented=False)
        genai.Client.assert_not_called()
        interactions.create.assert_not_called()

    def test_rejects_invalid_mime_signature_and_oversized_image_before_network(self):
        google, genai, interactions = mock_genai()
        with patch.dict(sys.modules, {"google": google, "google.genai": genai}):
            with self.assertRaises(ValueError):
                self.provider.analyze_chart_crop(PNG_FIXTURE, "image/jpeg", user_consented=True)
            with self.assertRaises(ValueError):
                self.provider.analyze_chart_crop(PNG_FIXTURE, "image/gif", user_consented=True)
            with self.assertRaises(ValueError):
                self.provider.analyze_chart_crop(
                    b"\x89PNG\r\n\x1a\n" + b"x" * MAX_CHART_IMAGE_BYTES,
                    "image/png",
                    user_consented=True,
                )
        genai.Client.assert_not_called()
        interactions.create.assert_not_called()

    def test_passes_cropped_image_and_strict_schema_without_prediction_fields(self):
        google, genai, interactions = mock_genai()
        with patch.dict(sys.modules, {"google": google, "google.genai": genai}):
            result = self.provider.analyze_chart_crop(PNG_FIXTURE, "image/png", user_consented=True)

        self.assertTrue(result.visual_quality_gate_passed)
        self.assertEqual(result.visible_trend, "up")
        self.assertEqual(result.visible_candle_count, 14)
        self.assertEqual(result.candlestick_patterns, ("bullish_engulfing",))
        self.assertTrue(all(not hasattr(result, field) for field in ("direction", "confidence", "confidence_score")))
        genai.Client.assert_called_once_with(api_key="test-only-key")
        kwargs = interactions.create.call_args.kwargs
        self.assertEqual(kwargs["model"], "gemini-3.5-flash-lite")
        self.assertFalse(kwargs["store"])
        self.assertEqual(kwargs["input"][1]["mime_type"], "image/png")
        self.assertEqual(base64.b64decode(kwargs["input"][1]["data"]), PNG_FIXTURE)
        self.assertEqual(kwargs["response_format"]["mime_type"], "application/json")
        schema_keys = set(kwargs["response_format"]["schema"]["properties"])
        self.assertNotIn("direction", schema_keys)
        self.assertNotIn("confidence_score", schema_keys)

    def test_unclear_or_short_visual_input_is_not_sufficient(self):
        assessment = GeminiVisionProvider._parse_assessment(
            visual_response(
                candle_readability="partial",
                visible_candle_count=4,
                visible_trend="unknown",
                candlestick_patterns=["unclear"],
                visible_indicators=["unclear"],
            )
        )
        self.assertFalse(assessment.visual_quality_gate_passed)
        self.assertEqual(assessment.visible_trend, "unknown")

    def test_rejects_schema_extras_and_unsupported_patterns(self):
        with self.assertRaises(ValueError):
            GeminiVisionProvider._parse_assessment(visual_response(confidence_score=0.99))
        with self.assertRaises(ValueError):
            GeminiVisionProvider._parse_assessment(visual_response(candlestick_patterns=["guaranteed_win"]))
        with self.assertRaises(ValueError):
            GeminiVisionProvider._parse_assessment(visual_response(candlestick_patterns=[{"malformed": True}]))
        with self.assertRaises(ValueError):
            GeminiVisionProvider._parse_assessment(visual_response(visible_trend=[]))
        with self.assertRaises(ValueError):
            GeminiVisionProvider._parse_assessment(visual_response(candle_readability=None))
        with self.assertRaises(ValueError):
            GeminiVisionProvider._parse_assessment(visual_response(visual_issues=[{"untrusted": "text"}]))
        with self.assertRaises(ValueError):
            self.provider.analyze_chart_crop(PNG_FIXTURE, ["image/png"], user_consented=True)

    def test_api_failure_is_redacted(self):
        google, genai, _ = mock_genai(error=RuntimeError("secret-value-must-not-leak"))
        with patch.dict(sys.modules, {"google": google, "google.genai": genai}):
            with self.assertRaisesRegex(RuntimeError, "provider details were redacted") as caught:
                self.provider.analyze_chart_crop(PNG_FIXTURE, "image/png", user_consented=True)
        self.assertNotIn("secret-value-must-not-leak", str(caught.exception))

    def test_requires_server_key_and_model(self):
        no_key = GeminiVisionProvider(api_key="", model="model")
        no_model = GeminiVisionProvider(api_key="key", model="")
        with self.assertRaises(ProviderNotConfigured):
            no_key.analyze_chart_crop(PNG_FIXTURE, "image/png", user_consented=True)
        with self.assertRaises(ProviderNotConfigured):
            no_model.analyze_chart_crop(PNG_FIXTURE, "image/png", user_consented=True)


if __name__ == "__main__":
    unittest.main()
