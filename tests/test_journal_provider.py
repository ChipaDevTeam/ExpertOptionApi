import tempfile
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from signal_assistant.engine import Signal
from signal_assistant.journal import SignalJournal
from signal_assistant.providers import GeminiProvider, ProviderNotConfigured


def sample_signal():
    return Signal(
        direction="WAIT", asset_name="EUR/USD", timeframe="1m",
        timestamp="2026-12-20T12:00:00+00:00", confidence_score=None,
        supporting_indicators=(), trend_direction="UNKNOWN",
        market_condition="UNKNOWN", risk_level="UNKNOWN",
        explanation="Test record", review_condition="Review next complete frame.",
        quality_notes=("offline test",),
    )


class JournalTests(unittest.TestCase):
    def test_round_trip_and_rule_gated_outcome(self):
        with tempfile.TemporaryDirectory() as directory:
            journal = SignalJournal(Path(directory) / "signals.sqlite3")
            signal_id = journal.record(sample_signal())
            self.assertIsNone(journal.verified_accuracy())
            with self.assertRaises(ValueError):
                journal.record_outcome(signal_id, "CORRECT", " ")
            journal.record_outcome(signal_id, "CORRECT", "Outcome measured at next candle close")
            self.assertEqual(journal.verified_accuracy(), 1.0)
            saved = journal.recent(1)[0]
            self.assertEqual(saved["direction"], "WAIT")
            self.assertEqual(saved["supporting_indicators"], [])

    def test_only_known_signals_and_outcomes_are_accepted(self):
        with tempfile.TemporaryDirectory() as directory:
            journal = SignalJournal(Path(directory) / "signals.sqlite3")
            invalid = sample_signal().__class__(
                direction="BUY", asset_name=None, timeframe=None,
                timestamp="2026-12-20T12:00:00+00:00", confidence_score=None,
                supporting_indicators=(), trend_direction="UNKNOWN",
                market_condition="UNKNOWN", risk_level="UNKNOWN", explanation="x",
                review_condition="x", quality_notes=(),
            )
            with self.assertRaises(ValueError):
                journal.record(invalid)
            signal_id = journal.record(sample_signal())
            with self.assertRaises(ValueError):
                journal.record_outcome(signal_id, "WIN", "not a documented rule")


class ProviderTests(unittest.TestCase):
    def test_gemini_provider_requires_a_key_before_network_use(self):
        provider = GeminiProvider(api_key=None, model="test-model")
        signal = sample_signal()
        with self.assertRaises(ProviderNotConfigured):
            provider.explain(signal)

    def test_gemini_provider_requires_an_explicit_model(self):
        provider = GeminiProvider(api_key="x", model=None)
        with self.assertRaises(ProviderNotConfigured):
            provider.explain(sample_signal())

    def test_gemini_interactions_contract_uses_create_and_nonstored_request(self):
        interactions = types.SimpleNamespace(create=Mock(return_value=types.SimpleNamespace(output_text="Human-readable explanation")))
        client = types.SimpleNamespace(interactions=interactions)
        genai = types.ModuleType("google.genai")
        genai.Client = Mock(return_value=client)
        google = types.ModuleType("google")
        google.genai = genai
        provider = GeminiProvider(api_key="test-only", model="test-model")

        with patch.dict(sys.modules, {"google": google, "google.genai": genai}):
            self.assertEqual(provider.explain(sample_signal()), "Human-readable explanation")

        genai.Client.assert_called_once_with(api_key="test-only")
        interactions.create.assert_called_once()
        self.assertEqual(interactions.create.call_args.kwargs["model"], "test-model")
        self.assertFalse(interactions.create.call_args.kwargs["store"])


if __name__ == "__main__":
    unittest.main()
