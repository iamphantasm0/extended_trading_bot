"""
Order Manager
=============

Handles order placement, cancellation, and optimal price calculation.
"""

from decimal import Decimal
from datetime import datetime, timedelta, timezone
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from x10.perpetual.trading_client import PerpetualTradingClient
    from x10.perpetual.orders import OrderSide

from ..utils import get_logger

logger = get_logger(__name__)


class OrderManager:
    """
    Manages order operations for the trading bot.
    
    Responsibilities:
    - Place volume generation orders
    - Place directional orders
    - Cancel stale orders
    - Calculate optimal order prices
    """
    
    def __init__(
        self,
        trading_client: "PerpetualTradingClient",
        market: str,
        spread_percentage: float = 0.1,
        quantity_precision: int = 3,
        price_precision: int = 2,
        order_max_age_minutes: int = 15,
    ):
        self.trading_client = trading_client
        self.market = market
        self.spread_percentage = spread_percentage
        self.quantity_precision = quantity_precision
        self.price_precision = price_precision
        self.order_max_age_minutes = order_max_age_minutes

        # Stats tracking
        self.orders_placed = 0
        self.total_volume = Decimal("0")
    
    async def calculate_optimal_price(
        self,
        side: "OrderSide",
        market_price: Decimal,
        aggressive: bool = False,
    ) -> Decimal:
        """
        Calculate optimal order price based on current market conditions.
        
        Args:
            side: BUY or SELL
            market_price: Current market price
            aggressive: If True, use tighter spread for faster fills
            
        Returns:
            Optimal price for the order
        """
        from x10.perpetual.orders import OrderSide
        
        spread = market_price * Decimal(self.spread_percentage) / Decimal(100)
        
        if aggressive:
            spread = spread / Decimal(2)
        
        if side == OrderSide.BUY:
            price = market_price - spread
        else:
            price = market_price + spread
        
        return price.quantize(Decimal(f"0.{'0' * self.price_precision}"))
    
    async def place_order(
        self,
        side: "OrderSide",
        size: Decimal,
        price: Decimal,
        post_only: bool = True,
        reduce_only: bool = False,
        expire_minutes: int = 60,
    ) -> Optional[object]:
        """
        Place an order on the exchange.
        
        Args:
            side: BUY or SELL
            size: Order size
            price: Order price
            post_only: Only place as maker order
            reduce_only: Only reduce existing position
            expire_minutes: Order expiration time in minutes
            
        Returns:
            Order object if successful, None otherwise
        """
        try:
            expire_time = datetime.now(timezone.utc) + timedelta(minutes=expire_minutes)
            
            logger.info(f"Placing order: {side.name} {size} {self.market} @ ${price}")
            
            response = await self.trading_client.place_order(
                market_name=self.market,
                amount_of_synthetic=size,
                price=price,
                side=side,
                reduce_only=reduce_only,
                post_only=post_only,
                expire_time=expire_time,
            )
            
            order = response.data
            self.orders_placed += 1
            self.total_volume += size * price
            
            logger.info(f"[OK] Order placed: ID {order.id}")
            return order
            
        except Exception as e:
            logger.error(f"Error placing order: {e}")
            return None
    
    async def cancel_old_orders(self, max_age_minutes: int = None) -> int:
        """
        Cancel orders older than specified age.

        Args:
            max_age_minutes: Maximum order age before cancellation (uses config default if None)

        Returns:
            Number of orders cancelled
        """
        if max_age_minutes is None:
            max_age_minutes = self.order_max_age_minutes
        import time
        
        try:
            response = await self.trading_client.account.get_open_orders(
                market_names=[self.market]
            )
            
            if not response.data:
                return 0
            
            current_time = time.time() * 1000
            max_age_ms = max_age_minutes * 60 * 1000
            orders_to_cancel = []
            
            for order in response.data:
                if current_time - order.created_time > max_age_ms:
                    orders_to_cancel.append(order.id)
            
            if orders_to_cancel:
                logger.info(f"Canceling {len(orders_to_cancel)} old orders")
                await self.trading_client.orders.mass_cancel(order_ids=orders_to_cancel)
                
            return len(orders_to_cancel)
            
        except Exception as e:
            logger.error(f"Error canceling old orders: {e}")
            return 0
    
    async def cancel_all_orders(self) -> bool:
        """Cancel all open orders."""
        try:
            response = await self.trading_client.account.get_open_orders(
                market_names=[self.market]
            )

            if not response.data:
                logger.info("No open orders to cancel")
                return True

            order_ids = [order.id for order in response.data]
            logger.info(f"Canceling {len(order_ids)} open orders")
            await self.trading_client.orders.mass_cancel(order_ids=order_ids)
            logger.info("[OK] All orders cancelled")
            return True
        except Exception as e:
            logger.error(f"Error canceling all orders: {e}")
            return False

