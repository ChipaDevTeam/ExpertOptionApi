from pathlib import Path
import os
import tempfile
import unittest
from unittest.mock import patch

from signal_assistant.engine import Signal
from signal_assistant.journal import SignalJournal


def sample_signal():
    return Signal(
        direction="WAIT", asset_name="EUR/USD", timeframe="1m",
        timestamp="2026-12-20T12:00:00+00:00", confidence_score=None,
        supporting_indicators=(), trend_direction="UNKNOWN",
        market_condition="UNKNOWN", risk_level="UNKNOWN",
        explanation="Test record", review_condition="Review next complete frame.",
        quality_notes=("offline test",),
    )


class ConnectionSpy:
    def __init__(self, connection):
        self.connection = connection
        self.closed = False

    def __getattr__(self, name):
        return getattr(self.connection, name)

    def __enter__(self):
        self.connection.__enter__()
        return self

    def __exit__(self, exc_type, exc, traceback):
        return self.connection.__exit__(exc_type, exc, traceback)

    def close(self):
        self.closed = True
        self.connection.close()


class JournalLifecycleTests(unittest.TestCase):
    def test_relative_database_path_is_resolved_at_construction(self):
        with tempfile.TemporaryDirectory() as directory:
            old_cwd = os.getcwd()
            try:
                os.chdir(directory)
                journal = SignalJournal("data/signals.sqlite3")
                expected = Path(directory, "data", "signals.sqlite3").resolve()
                self.assertEqual(Path(journal.database_path), expected)
                os.chdir("/")
                signal_id = journal.record(sample_signal())
                self.assertEqual(signal_id, 1)
            finally:
                os.chdir(old_cwd)

    def test_database_connections_are_closed_after_each_operation(self):
        with tempfile.TemporaryDirectory() as directory:
            journal = SignalJournal(Path(directory) / "signals.sqlite3")
            real_connect = journal._connect
            spies = []

            def connect_spy():
                spy = ConnectionSpy(real_connect())
                spies.append(spy)
                return spy

            with patch.object(journal, "_connect", side_effect=connect_spy):
                journal.record(sample_signal())
                journal.recent()
                journal.verified_accuracy()
            self.assertEqual(len(spies), 3)
            self.assertTrue(all(spy.closed for spy in spies))

    def test_dockerignore_excludes_journal_and_sidecar_files_but_not_tests(self):
        rules = (Path(__file__).resolve().parents[1] / ".dockerignore").read_text(encoding="utf-8")
        lines = {line.strip() for line in rules.splitlines()}
        self.assertIn("*.sqlite3", lines)
        self.assertIn("*.sqlite3-*", lines)
        self.assertNotIn("tests", lines)
        self.assertNotIn("/tests", lines)
        self.assertNotIn("tests/**", lines)


if __name__ == "__main__":
    unittest.main()
