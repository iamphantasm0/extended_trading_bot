"""
Trading Strategies Module
=========================

Pluggable trading strategy implementations.
"""

from .base import TradingStrategy, Signal
from .volume_strategy import VolumeStrategy
from .trend_following import TrendFollowingStrategy

__all__ = ["TradingStrategy", "Signal", "VolumeStrategy", "TrendFollowingStrategy"]

