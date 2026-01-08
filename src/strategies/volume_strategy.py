"""
Volume Generation Strategy
==========================

Strategy for generating trading volume with minimal directional risk.
"""

import random
from decimal import Decimal
from typing import Optional

from .base import TradingStrategy, Signal, SignalType
from ..utils import get_logger

logger = get_logger(__name__)


class VolumeStrategy(TradingStrategy):
    """
    Strategy for generating trading volume.
    
    Places random buy/sell orders to generate volume while
    maintaining market neutrality over time.
    """
    
    def __init__(
        self,
        min_size: float = 0.001,
        max_size: float = 0.01,
        name: str = "VolumeGeneration",
    ):
        super().__init__(name)
        self.min_size = Decimal(str(min_size))
        self.max_size = Decimal(str(max_size))
    
    async def evaluate(
        self,
        market_price: Decimal,
        position_side: Optional[str],
        position_size: Decimal,
    ) -> Optional[Signal]:
        """
        Generate a buy/sell signal for volume generation with position awareness.
        """
        if not self.enabled:
            return None
        
        # Skip if position is already at maximum size to avoid exceeding limits
        if position_size >= self.max_size:
            logger.debug("Maximum position size reached, skipping volume generation")
            return None
        
        # Random side selection for market neutrality, but consider current position
        # Avoid adding to position if already at risky levels
        if position_size > self.max_size * Decimal("0.8"):  # 80% of max
            # Prefer opposite side if position is getting large
            if position_side == "LONG":
                signal_type = SignalType.SELL
            elif position_side == "SHORT":
                signal_type = SignalType.BUY
            else:
                signal_type = random.choice([SignalType.BUY, SignalType.SELL])
        else:
            # Normal random selection when position is manageable
            signal_type = random.choice([SignalType.BUY, SignalType.SELL])
        
        return Signal(
            signal_type=signal_type,
            strength=0.5,  # Medium strength - not a strong directional signal
            reason="Volume generation trade",
        )
    
    def calculate_size(
        self,
        signal: Signal,
        available_balance: Decimal,
        max_size: Decimal,
    ) -> Decimal:
        """Calculate random size within configured range."""
        # Random size within range
        size_range = float(self.max_size - self.min_size)
        random_size = float(self.min_size) + random.random() * size_range
        size = Decimal(str(random_size))
        
        # Respect maximum size limit
        return min(size, max_size, self.max_size)

