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
    from x10.perpetual.orders import OrderSide, OrderTpslType
    from x10.perpetual.order_object import OrderTpslTriggerParam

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
    
    def calculate_tp_sl_prices(
        self,
        entry_price: Decimal,
        side: str,  # "LONG" or "SHORT"
        take_profit_pct: Decimal,
        stop_loss_pct: Decimal,
        leverage: int = 10,  # Add leverage parameter
    ) -> tuple[Decimal, Decimal]:
        """
        Calculate take-profit and stop-loss prices from percentages with leverage awareness.
        
        Args:
            entry_price: Entry price of the position
            side: "LONG" or "SHORT"
            take_profit_pct: Take profit percentage (e.g., 3.0 for 3%)
            stop_loss_pct: Stop loss percentage (e.g., 2.0 for 2%)
            leverage: Trading leverage (affects liquidation calculation)
            
        Returns:
            Tuple of (take_profit_price, stop_loss_price)
        """
        if side == "LONG":
            # For LONG: TP above entry, SL below entry
            tp_price = entry_price * (Decimal("1") + take_profit_pct / Decimal("100"))
            sl_price = entry_price * (Decimal("1") - stop_loss_pct / Decimal("100"))
        else:  # SHORT
            # For SHORT: TP below entry, SL above entry
            tp_price = entry_price * (Decimal("1") - take_profit_pct / Decimal("100"))
            sl_price = entry_price * (Decimal("1") + stop_loss_pct / Decimal("100"))
        
        # Round to price precision before liquidation checks
        tp_price = tp_price.quantize(Decimal(f"0.{'0' * self.price_precision}"))
        sl_price = sl_price.quantize(Decimal(f"0.{'0' * self.price_precision}"))
        
        # Calculate approximate liquidation price (simplified - actual depends on funding, fees, etc.)
        liquidation_buffer = Decimal("0.5")  # 0.5% buffer to avoid liquidation
        if side == "LONG":
            # For LONG: liquidation happens when price drops
            liquidation_price = entry_price * (Decimal("1") - Decimal("1") / Decimal(str(leverage)))
            liquidation_price = liquidation_price.quantize(Decimal(f"0.{'0' * self.price_precision}"))
            # For LONG, stop loss should be below entry price, but not below liquidation price
            safe_sl_price = liquidation_price + (liquidation_price * liquidation_buffer / Decimal("100"))
            safe_sl_price = safe_sl_price.quantize(Decimal(f"0.{'0' * self.price_precision}"))
            # If calculated SL is below safe level, adjust it up
            if sl_price < safe_sl_price:
                logger.warning(f"Adjusted stop loss from {sl_price} to {safe_sl_price} to avoid liquidation")
                sl_price = safe_sl_price
        else:  # SHORT
            # For SHORT: liquidation happens when price rises
            liquidation_price = entry_price * (Decimal("1") + Decimal("1") / Decimal(str(leverage)))
            liquidation_price = liquidation_price.quantize(Decimal(f"0.{'0' * self.price_precision}"))
            # For SHORT, stop loss should be above entry price, but not above liquidation price
            safe_sl_price = liquidation_price - (liquidation_price * liquidation_buffer / Decimal("100"))
            safe_sl_price = safe_sl_price.quantize(Decimal(f"0.{'0' * self.price_precision}"))
            # If calculated SL is above liquidation level, adjust it down
            if sl_price > safe_sl_price:
                logger.warning(f"Adjusted stop loss from {sl_price} to {safe_sl_price} to avoid liquidation")
                sl_price = safe_sl_price
        
        # Round to price precision
        tp_price = tp_price.quantize(Decimal(f"0.{'0' * self.price_precision}"))
        sl_price = sl_price.quantize(Decimal(f"0.{'0' * self.price_precision}"))
        
        return tp_price, sl_price
    
    async def place_order(
        self,
        side: "OrderSide",
        size: Decimal,
        price: Decimal,
        post_only: bool = True,
        reduce_only: bool = False,
        expire_minutes: int = 60,
        take_profit_price: Optional[Decimal] = None,
        stop_loss_price: Optional[Decimal] = None,
        tp_sl_type: Optional["OrderTpslType"] = None,
    ) -> Optional[object]:
        """
        Place an order on the exchange with optional TP/SL.
        
        Args:
            side: BUY or SELL
            size: Order size
            price: Order price
            post_only: Only place as maker order
            reduce_only: Only reduce existing position
            expire_minutes: Order expiration time in minutes
            take_profit_price: Take profit trigger price (optional)
            stop_loss_price: Stop loss trigger price (optional)
            tp_sl_type: OrderTpslType.ORDER or OrderTpslType.POSITION (defaults to POSITION if TP/SL provided)
            
        Returns:
            Order object if successful, None otherwise
        """
        try:
            expire_time = datetime.now(timezone.utc) + timedelta(minutes=expire_minutes)
            
            logger.info(f"Placing order: {side.name} {size} {self.market} @ ${price}")
            
            # Prepare TP/SL parameters if provided
            take_profit_param = None
            stop_loss_param = None
            final_tp_sl_type = tp_sl_type
            
            if take_profit_price or stop_loss_price:
                # Import here to avoid circular imports
                from x10.perpetual.orders import OrderTpslType
                from x10.perpetual.order_object import OrderTpslTriggerParam
                
                # Default to ORDER type if not specified (POSITION type is not supported)
                if final_tp_sl_type is None:
                    final_tp_sl_type = OrderTpslType.ORDER
                
                if take_profit_price:
                    # Create take profit trigger parameter
                    take_profit_param = OrderTpslTriggerParam(
                        trigger_price=take_profit_price,
                        trigger_price_type="LAST",  # Trigger on last traded price
                        price=take_profit_price,  # Execution price when triggered
                        price_type="LIMIT",  # Use limit order when triggered
                    )
                    logger.info(f"  Take Profit: ${take_profit_price}")
                
                if stop_loss_price:
                    # Create stop loss trigger parameter
                    stop_loss_param = OrderTpslTriggerParam(
                        trigger_price=stop_loss_price,
                        trigger_price_type="LAST",
                        price=stop_loss_price,
                        price_type="LIMIT",
                    )
                    logger.info(f"  Stop Loss: ${stop_loss_price}")
            
            response = await self.trading_client.place_order(
                market_name=self.market,
                amount_of_synthetic=size,
                price=price,
                side=side,
                reduce_only=reduce_only,
                post_only=post_only,
                expire_time=expire_time,
                tp_sl_type=final_tp_sl_type,
                take_profit=take_profit_param,
                stop_loss=stop_loss_param,
            )
            
            order = response.data
            self.orders_placed += 1
            self.total_volume += size * price
            
            logger.info(f"[OK] Order placed: ID {order.id}")
            if take_profit_param or stop_loss_param:
                logger.info("  Native TP/SL attached to order")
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

