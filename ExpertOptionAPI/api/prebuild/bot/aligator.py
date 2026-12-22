"""Legacy import path for an offline, signal-only Alligator-style helper."""

from ExpertOptionAPI.indicators import _AlligatorIndicator


class AlligatorIndicator(_AlligatorIndicator):
    """Return CALL/PUT/WAIT candidates; this module never connects or places orders."""


__all__ = ["AlligatorIndicator"]
