"""
Trend Following Strategy
========================

Strategy that follows market trends using price momentum.
"""

from collections import deque
from decimal import Decimal
from typing import Optional

from .base import TradingStrategy, Signal, SignalType
from ..utils import get_logger

logger = get_logger(__name__)


class TrendFollowingStrategy(TradingStrategy):
    """
    Simple trend following strategy using price momentum.
    
    Generates buy signals when price is trending up,
    sell signals when price is trending down.
    """
    
    def __init__(
        self,
        lookback_periods: int = 10,
        threshold_pct: float = 0.5,
        min_size: float = 0.001,
        max_size: float = 0.01,
        name: str = "TrendFollowing",
    ):
        super().__init__(name)
        self.lookback_periods = lookback_periods
        self.threshold_pct = Decimal(str(threshold_pct))
        self.min_size = Decimal(str(min_size))
        self.max_size = Decimal(str(max_size))
        
        # Price history for trend calculation
        self.price_history: deque[Decimal] = deque(maxlen=lookback_periods)
    
    def _calculate_momentum(self) -> Optional[Decimal]:
        """Calculate price momentum as percentage change."""
        if len(self.price_history) < 2:
            return None
        
        oldest = self.price_history[0]
        newest = self.price_history[-1]
        
        if oldest == 0:
            return None
        
        return ((newest - oldest) / oldest) * 100
    
    async def evaluate(
        self,
        market_price: Decimal,
        position_side: Optional[str],
        position_size: Decimal,
    ) -> Optional[Signal]:
        """
        Evaluate trend and generate signal if strong enough.
        """
        if not self.enabled:
            return None
        
        # Update price history
        self.price_history.append(market_price)
        
        # Need enough history
        if len(self.price_history) < self.lookback_periods:
            logger.debug(
                f"Building price history: {len(self.price_history)}/{self.lookback_periods}"
            )
            return None
        
        momentum = self._calculate_momentum()
        if momentum is None:
            return None
        
        # Check if momentum exceeds threshold
        if momentum > self.threshold_pct:
            strength = min(float(momentum / self.threshold_pct) / 2, 1.0)
            return Signal(
                signal_type=SignalType.BUY,
                strength=strength,
                reason=f"Uptrend detected: {momentum:.2f}% momentum",
            )
        
        if momentum < -self.threshold_pct:
            strength = min(float(abs(momentum) / self.threshold_pct) / 2, 1.0)
            return Signal(
                signal_type=SignalType.SELL,
                strength=strength,
                reason=f"Downtrend detected: {momentum:.2f}% momentum",
            )
        
        return None
    
    def calculate_size(
        self,
        signal: Signal,
        available_balance: Decimal,
        max_size: Decimal,
    ) -> Decimal:
        """Calculate size based on signal strength."""
        # Scale size by signal strength
        size_range = self.max_size - self.min_size
        size = self.min_size + (size_range * Decimal(str(signal.strength)))
        
        return min(size, max_size, self.max_size)
    
    def reset(self) -> None:
        """Reset price history."""
        self.price_history.clear()

