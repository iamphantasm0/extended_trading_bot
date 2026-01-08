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
        self.filled_volume = Decimal("0")
        self.cumulative_filled_volume = Decimal("0")
        self.total_filled_orders = 0  # Track total number of filled orders
        self.filled_orders_cache = {}  # Cache to track filled status of orders
    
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
            import time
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
            
            logger.info(f"[OK] Order placed: ID {order.id}")
            if take_profit_param or stop_loss_param:
                logger.info("  Native TP/SL attached to order")
            
            # Add order to cache with initial status
            self.filled_orders_cache[order.id] = {
                'size': size,
                'price': price,
                'filled_qty': Decimal('0'),
                'average_price': Decimal('0'),
                'status': 'NEW',
                'created_time': time.time()
            }
            
            return order
            
        except Exception as e:
            error_msg = str(e).lower()
            # If it's the specific balance error, we should raise it so the bot can handle it
            if "order cost exceeds available balance" in error_msg or "code 1140" in error_msg:
                logger.error(f"Error placing order: {e}")
                raise  # Re-raise the exception for the bot to handle
            else:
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
    
    async def update_filled_volume(self):
        """
        Update filled volume by checking status of recent orders.
        """
        if not self.filled_orders_cache:
            return
        
        try:
            # Fetch open orders to check filled quantities
            open_orders_map = {}
            try:
                open_orders_response = await self.trading_client.account.get_open_orders()
                
                if open_orders_response and open_orders_response.data:
                    for order in open_orders_response.data:
                        open_orders_map[order.id] = order
            except Exception as e:
                error_str = str(e).lower()
                # Specifically handle validation errors caused by missing fields in API response
                if "validation error" in error_str or "field required" in error_str or "missing" in error_str:
                    logger.warning(f"Validation error in open orders response, using partial data: {e}")
                    # Even if there's a validation error, try to continue with whatever data we can get
                    pass
                else:
                    logger.error(f"Error fetching open orders: {e}")
                # Continue with empty map if fetching fails
                pass
            
            # Also fetch recent order history to get filled orders that are no longer open
            history_map = {}
            try:
                history_response = await self.trading_client.account.get_orders_history(
                    market_names=[self.market],
                    limit=100
                )
                
                if history_response and history_response.data:
                    for order in history_response.data:
                        history_map[order.id] = order
            except Exception as e:
                error_str = str(e).lower()
                # Specifically handle validation errors caused by missing fields in API response
                if "validation error" in error_str or "field required" in error_str or "missing" in error_str:
                    logger.warning(f"Validation error in order history response, using partial data: {e}")
                    # Try to get a fresh response with a smaller limit to avoid problematic orders
                    try:
                        small_history_response = await self.trading_client.account.get_orders_history(
                            market_names=[self.market],
                            limit=20  # Smaller limit to potentially avoid problematic orders
                        )
                        if small_history_response and small_history_response.data:
                            for order in small_history_response.data:
                                history_map[order.id] = order
                    except Exception:
                        pass  # If this also fails, continue with empty map
                else:
                    logger.error(f"Error fetching order history: {e}")
                # Continue with empty or partial map if fetching fails
                pass
                
                # Track new filled volume to add to cumulative
                new_filled_volume = Decimal("0")
                
                for order_id, cached_order in self.filled_orders_cache.items():
                    initial_filled_value = cached_order['filled_qty'] * cached_order['average_price']
                    initial_filled_qty = cached_order['filled_qty']
                    
                    # Check if order is in open orders
                    if order_id in open_orders_map:
                        order_data = open_orders_map[order_id]
                        filled_qty = getattr(order_data, 'filled_qty', Decimal('0')) or Decimal('0')
                        average_price = getattr(order_data, 'average_price', Decimal('0')) or Decimal('0')
                        
                        # Update cached values
                        cached_order['filled_qty'] = filled_qty
                        cached_order['average_price'] = average_price
                        cached_order['status'] = getattr(order_data, 'status', 'NEW')
                        
                        # Calculate filled value for this order
                        current_filled_value = filled_qty * average_price
                        
                        # Add any newly filled volume to the new filled volume tracker
                        if current_filled_value > initial_filled_value:
                            new_filled_volume += (current_filled_value - initial_filled_value)
                        
                        # Increment filled orders counter if this order just became fully filled
                        # (was not fully filled before, but is fully filled now)
                        order_size = cached_order.get('size', Decimal('0'))
                        if initial_filled_qty < order_size and filled_qty == order_size and filled_qty > Decimal('0'):
                            self.total_filled_orders += 1
                            logger.info(f"Order {order_id} fully filled: {filled_qty} @ ${average_price}")
                    # Check if order is in history (closed orders)
                    elif order_id in history_map:
                        order_data = history_map[order_id]
                        filled_qty = getattr(order_data, 'filled_qty', Decimal('0')) or Decimal('0')
                        average_price = getattr(order_data, 'average_price', Decimal('0')) or Decimal('0')
                        
                        # Update cached values
                        cached_order['filled_qty'] = filled_qty
                        cached_order['average_price'] = average_price
                        cached_order['status'] = getattr(order_data, 'status', 'FILLED')
                        
                        # Calculate filled value for this order
                        current_filled_value = filled_qty * average_price
                        
                        # Add any newly filled volume to the new filled volume tracker
                        if current_filled_value > initial_filled_value:
                            new_filled_volume += (current_filled_value - initial_filled_value)
                        
                        # Increment filled orders counter if this order just became fully filled
                        # (was not fully filled before, but is fully filled now)
                        order_size = cached_order.get('size', Decimal('0'))
                        if initial_filled_qty < order_size and filled_qty == order_size and filled_qty > Decimal('0'):
                            self.total_filled_orders += 1
                            logger.info(f"Order {order_id} fully filled: {filled_qty} @ ${average_price}")
                    else:
                        # Order not found in either open or history - it might be very old
                        # Calculate filled value based on cached values
                        current_filled_value = cached_order['filled_qty'] * cached_order['average_price']
                        
                        # Add any newly filled volume to the new filled volume tracker
                        if current_filled_value > initial_filled_value:
                            new_filled_volume += (current_filled_value - initial_filled_value)
                
                # Add newly filled volume to cumulative total
                self.cumulative_filled_volume += new_filled_volume
                
                # Update the current filled volume (for currently filled but not yet cleared orders)
                current_filled_total = Decimal("0")
                for cached_order in self.filled_orders_cache.values():
                    if cached_order['filled_qty'] > Decimal('0') and cached_order['average_price'] > Decimal('0'):
                        current_filled_total += cached_order['filled_qty'] * cached_order['average_price']
                self.filled_volume = current_filled_total
                
        except AttributeError as e:
            logger.error(f"Attribute error fetching order status: {e}")
        except Exception as e:
            logger.error(f"Error updating filled volume: {e}")
        
        # Clean up old orders from cache to prevent memory issues
        self.cleanup_old_orders()
    
    def cleanup_old_orders(self, max_age_minutes=None):
        """
        Clean up old orders from the cache that are no longer needed.
        """
        import time
        current_time = time.time()
        
        # Use the same max age as order cancellation, default to config
        if max_age_minutes is None:
            max_age_minutes = self.order_max_age_minutes
        
        # Calculate max age in seconds
        max_age_seconds = max_age_minutes * 60
        
        # Find orders to remove (fully filled orders or old cancelled orders)
        orders_to_remove = []
        for order_id, order_info in self.filled_orders_cache.items():
            # Check if order is fully filled or cancelled and old
            status = order_info.get('status', 'NEW')
            filled_qty = order_info.get('filled_qty', Decimal('0'))
            original_size = order_info.get('size', Decimal('0'))
            created_time = order_info.get('created_time', current_time)
            
            # Calculate age in seconds
            order_age_seconds = current_time - created_time
            
            # Remove if order is fully filled or cancelled/expired and older than max age
            should_remove = (status in ['FILLED']) or (
                status in ['CANCELLED', 'REJECTED', 'EXPIRED'] and 
                order_age_seconds > max_age_seconds
            )  # Unfilled cancelled/rejected/expired orders that are old
            if should_remove:
                orders_to_remove.append(order_id)
        
        # Remove the orders
        for order_id in orders_to_remove:
            del self.filled_orders_cache[order_id]
        
        if orders_to_remove:
            logger.info(f"Cleaned up {len(orders_to_remove)} old orders from cache")

