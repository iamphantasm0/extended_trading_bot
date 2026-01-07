"""
Extended Trading Bot - Source Package
======================================

Modular trading bot for Extended (x10) perpetual DEX.
"""

__version__ = "1.0.0"

from .bot import TradingBot
from .config import BotConfig

__all__ = ["TradingBot", "BotConfig", "__version__"]

