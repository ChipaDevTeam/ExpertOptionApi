"""Offline test runner. Legacy broker polling and order calls were intentionally removed."""

import unittest


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.discover("tests", pattern="test_signal_engine.py")
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(not result.wasSuccessful())
