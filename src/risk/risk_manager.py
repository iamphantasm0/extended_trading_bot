"""
Risk Manager
============

Handles stop-loss, take-profit, position limits, and leverage controls.
"""

from decimal import Decimal
from typing import Optional, TYPE_CHECKING
from enum import Enum

if TYPE_CHECKING:
    from ..trading import PositionManager, OrderManager

from ..utils import get_logger

logger = get_logger(__name__)


class RiskAction(Enum):
    """Actions that the risk manager can recommend."""
    NONE = "none"
    STOP_LOSS = "stop_loss"
    TAKE_PROFIT = "take_profit"
    REDUCE_POSITION = "reduce_position"


class RiskManager:
    """
    Manages risk for the trading bot.
    
    Responsibilities:
    - Monitor position P&L
    - Trigger stop-loss and take-profit
    - Enforce position size limits
    - Control leverage
    """
    
    def __init__(
        self,
        stop_loss_pct: float = 2.0,
        take_profit_pct: float = 3.0,
        max_position_size: float = 0.1,
        max_leverage: int = 10,
    ):
        self.stop_loss_pct = Decimal(str(stop_loss_pct))
        self.take_profit_pct = Decimal(str(take_profit_pct))
        self.max_position_size = Decimal(str(max_position_size))
        self.max_leverage = max_leverage
    
    def check_position_risk(
        self,
        pnl_percentage: Decimal,
    ) -> RiskAction:
        """
        Check if position should be closed based on P&L.
        
        Args:
            pnl_percentage: Current P&L as percentage
            
        Returns:
            RiskAction indicating what action to take
        """
        if pnl_percentage <= -self.stop_loss_pct:
            logger.warning(f"⚠️ Stop loss triggered at {pnl_percentage:.2f}%")
            return RiskAction.STOP_LOSS
        
        if pnl_percentage >= self.take_profit_pct:
            logger.info(f"✓ Take profit triggered at {pnl_percentage:.2f}%")
            return RiskAction.TAKE_PROFIT
        
        return RiskAction.NONE
    
    def validate_order_size(
        self,
        order_size: Decimal,
        current_position_size: Decimal,
        is_reducing: bool = False,
    ) -> Decimal:
        """
        Validate and potentially adjust order size based on limits.
        
        Args:
            order_size: Proposed order size
            current_position_size: Current position size
            is_reducing: Whether this order reduces position
            
        Returns:
            Validated order size (may be reduced)
        """
        if is_reducing:
            return order_size
        
        # Check if adding this order would exceed max position
        new_position = current_position_size + order_size
        
        if new_position > self.max_position_size:
            allowed_size = self.max_position_size - current_position_size
            if allowed_size <= 0:
                logger.warning("Max position size reached, order rejected")
                return Decimal("0")
            
            logger.warning(
                f"Order size reduced from {order_size} to {allowed_size} "
                f"(max position: {self.max_position_size})"
            )
            return allowed_size
        
        return order_size
    
    def should_allow_new_position(
        self,
        current_position_size: Decimal,
    ) -> bool:
        """
        Check if a new position can be opened.
        
        Args:
            current_position_size: Current position size
            
        Returns:
            True if new position is allowed
        """
        return current_position_size < self.max_position_size
    
    def log_risk_status(
        self,
        pnl_percentage: Optional[Decimal] = None,
        position_size: Optional[Decimal] = None,
    ) -> None:
        """Log current risk status."""
        status_parts = []
        
        if pnl_percentage is not None:
            status_parts.append(f"PnL: {pnl_percentage:.2f}%")
        
        if position_size is not None:
            usage = (position_size / self.max_position_size) * 100
            status_parts.append(f"Position: {position_size}/{self.max_position_size} ({usage:.1f}%)")
        
        if status_parts:
            logger.info(f"Risk Status: {' | '.join(status_parts)}")

