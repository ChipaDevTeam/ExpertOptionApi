"""Fail-closed compatibility surface for the former unofficial client.

The original distribution and import paths remain available, but account,
network, market-feed, and order behavior is intentionally disabled. Use the
independent ``signal_assistant`` package for local, offline analysis.
"""
from __future__ import annotations

from collections import OrderedDict
import datetime
import time

_DISABLED = "Legacy broker access is disabled; use only the local signal-analysis package."


def _raise_disabled(*args, **kwargs):
    raise RuntimeError(_DISABLED)


class EoApi:
    """Compatibility shell retaining the original public method signatures."""

    def __init__(self, token: str, server_region=None, *args, **kwargs):
        # Do not retain or use credentials, even when supplied by old callers.
        _raise_disabled()

    def Profile(self):
        return _raise_disabled()

    def GetCandles(self, id):
        return _raise_disabled()

    def GetCandlesHistory(self, periods: int = time.time(), interval: int = 10):
        return _raise_disabled()

    def Buy(self, amount: int = 1, type: str = "call", assetid: int = 240,
            exptime: int = 60, isdemo: int = 1, strike_time: int = int(time.time())):
        return _raise_disabled()

    def SetDemo(self):
        return _raise_disabled()

    def GetSingleCandles(self):
        return _raise_disabled()

    def GetMultipleCandlesFromNow(self, interval: int = 10):
        return _raise_disabled()

    def connect(self):
        return _raise_disabled()

    def reconnect(self):
        return _raise_disabled()

    def auto_ping(self):
        return _raise_disabled()

    def send_websocket_request(self, action: str, msg, ns: str = None):
        return _raise_disabled()

    def nested_dict(self, n, type):
        return _raise_disabled()

    def request_id(self):
        return _raise_disabled()

    def ping(self):
        return _raise_disabled()

    class FixSizeOrderedDict(OrderedDict):
        """Retained safe utility type from the legacy public class namespace."""

        def __init__(self, *args, max=0, **kwargs):
            self.max = max
            super().__init__(*args, **kwargs)
            self._trim()

        def __setitem__(self, key, value):
            super().__setitem__(key, value)
            self._trim()

        def _trim(self):
            while self.max > 0 and len(self) > self.max:
                self.popitem(last=False)


class _api:
    """Legacy internal client import retained only to fail closed."""

    def __init__(self, token: str) -> None:
        _raise_disabled()

    def _profile(self):
        return _raise_disabled()


class _Utils:
    """Legacy utility namespace; only deterministic time helpers remain active."""

    def __init__(self) -> None:
        pass

    @staticmethod
    def _validate(dt, roundTo):
        if dt is None:
            dt = datetime.datetime.now()
        if not isinstance(dt, datetime.datetime):
            raise TypeError("dt must be a datetime.datetime instance")
        if isinstance(roundTo, bool) or not isinstance(roundTo, (int, float)) or roundTo <= 0:
            raise ValueError("roundTo must be a positive number of seconds")
        return dt

    def roundTimeToTimestamp(self, dt=None, roundTo=60):
        """Round a datetime to the nearest interval and return a Unix timestamp."""
        dt = self._validate(dt, roundTo)
        seconds = (dt.replace(tzinfo=None) - dt.min).seconds
        rounding = (seconds + roundTo / 2) // roundTo * roundTo
        rounded_dt = dt + datetime.timedelta(0, rounding - seconds, -dt.microsecond)
        return rounded_dt.timestamp()

    def roundTimeToLastTimestamp(self, dt=None, roundTo=60):
        """Round a datetime down to the last interval and return a Unix timestamp."""
        dt = self._validate(dt, roundTo)
        seconds = (dt.replace(tzinfo=None) - dt.min).seconds
        rounding = seconds // roundTo * roundTo
        rounded_dt = dt - datetime.timedelta(seconds=seconds - rounding, microseconds=dt.microsecond)
        return int(rounded_dt.timestamp())
