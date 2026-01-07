"""
Position Manager
================

Handles position tracking, P&L calculation, and position updates.
"""

from decimal import Decimal
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from x10.perpetual.trading_client import PerpetualTradingClient

from ..utils import get_logger

logger = get_logger(__name__)


class Position:
    """Represents a trading position."""
    
    def __init__(
        self,
        side: str,
        size: Decimal,
        entry_price: Decimal,
    ):
        self.side = side
        self.size = size
        self.entry_price = entry_price
    
    def calculate_pnl_percentage(self, current_price: Decimal) -> Decimal:
        """Calculate P&L percentage based on current price."""
        if self.side == "LONG":
            return ((current_price - self.entry_price) / self.entry_price) * 100
        else:
            return ((self.entry_price - current_price) / self.entry_price) * 100
    
    def __repr__(self) -> str:
        return f"Position({self.side} {self.size} @ ${self.entry_price})"


class PositionManager:
    """
    Manages position tracking and updates.
    
    Responsibilities:
    - Track current position
    - Calculate P&L
    - Update position from exchange
    """
    
    def __init__(
        self,
        trading_client: "PerpetualTradingClient",
        market: str,
    ):
        self.trading_client = trading_client
        self.market = market
        self.current_position: Optional[Position] = None
        self._raw_position = None  # Store raw API response
    
    @property
    def has_position(self) -> bool:
        """Check if there's an open position."""
        return self.current_position is not None
    
    @property
    def position_size(self) -> Decimal:
        """Get current position size."""
        if self.current_position:
            return self.current_position.size
        return Decimal("0")
    
    @property
    def position_side(self) -> Optional[str]:
        """Get current position side (LONG/SHORT)."""
        if self.current_position:
            return self.current_position.side
        return None
    
    async def update(self) -> Optional[Position]:
        """
        Fetch and update current position from exchange.
        
        Returns:
            Current Position or None if no position
        """
        try:
            response = await self.trading_client.account.get_positions(
                market_names=[self.market]
            )
            
            if response.data and len(response.data) > 0:
                pos = response.data[0]
                self._raw_position = pos
                self.current_position = Position(
                    side=pos.side,
                    size=Decimal(pos.size),
                    entry_price=Decimal(pos.open_price),
                )
                logger.info(f"Current Position: {self.current_position}")
            else:
                self._raw_position = None
                self.current_position = None
                logger.info("No open position")
            
            return self.current_position
            
        except Exception as e:
            logger.error(f"Error updating position: {e}")
            return self.current_position
    
    def get_pnl_percentage(self, current_price: Decimal) -> Optional[Decimal]:
        """
        Get current P&L percentage.
        
        Args:
            current_price: Current market price
            
        Returns:
            P&L percentage or None if no position
        """
        if not self.current_position:
            return None
        return self.current_position.calculate_pnl_percentage(current_price)

