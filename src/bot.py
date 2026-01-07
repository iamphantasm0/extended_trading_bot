"""
Trading Bot Coordinator
=======================

Main bot class that coordinates all trading components.
"""

import asyncio
import signal
import sys
from decimal import Decimal
from typing import Optional

from x10.perpetual.accounts import StarkPerpetualAccount
from x10.perpetual.configuration import TESTNET_CONFIG, MAINNET_CONFIG
from x10.perpetual.orders import OrderSide, OrderTpslType
from x10.perpetual.trading_client import PerpetualTradingClient

from .config import BotConfig
from .trading import OrderManager, PositionManager, MarketDataService
from .risk import RiskManager
from .risk.risk_manager import RiskAction
from .strategies import TradingStrategy
from .utils import get_logger

logger = get_logger(__name__)


class TradingBot:
    """
    Main trading bot coordinator.
    
    Uses dependency injection for all components, making it
    testable and extensible.
    """
    
    def __init__(
        self,
        config: BotConfig,
        strategies: list[TradingStrategy],
    ):
        self.config = config
        self.strategies = strategies
        self.is_running = False
        self.shutdown_event = asyncio.Event()
        
        # Runtime tracking
        self.start_time = None
        
        # PnL tracking
        self.initial_realised_pnl = Decimal("0")
        self.initial_unrealised_pnl = Decimal("0")

        # Components (initialized in initialize())
        self.trading_client: Optional[PerpetualTradingClient] = None
        self.order_manager: Optional[OrderManager] = None
        self.position_manager: Optional[PositionManager] = None
        self.market_data: Optional[MarketDataService] = None
        self.risk_manager: Optional[RiskManager] = None
    
    async def initialize(self) -> bool:
        """
        Initialize all bot components.
        
        Returns:
            True if initialization successful
        """
        try:
            logger.info("Initializing Trading Bot...")
            
            # Validate configuration
            errors = self.config.validate()
            if errors:
                for error in errors:
                    logger.error(f"Config error: {error}")
                return False
            
            # Create account
            stark_account = StarkPerpetualAccount(
                vault=self.config.api.vault_id,
                private_key=self.config.api.private_key,
                public_key=self.config.api.public_key,
                api_key=self.config.api.api_key,
            )
            
            # Choose network config
            network_config = TESTNET_CONFIG if self.config.api.use_testnet else MAINNET_CONFIG
            
            # Create trading client
            self.trading_client = PerpetualTradingClient(network_config, stark_account)
            
            env_name = "Testnet" if self.config.api.use_testnet else "Mainnet"
            logger.info(f"[OK] Connected to Extended {env_name}")
            
            # Set leverage for the market
            await self._set_leverage_with_fallback()
            
            # Initialize components
            self.market_data = MarketDataService(
                trading_client=self.trading_client,
                market=self.config.trading.market,
            )
            
            self.position_manager = PositionManager(
                trading_client=self.trading_client,
                market=self.config.trading.market,
            )
            
            self.order_manager = OrderManager(
                trading_client=self.trading_client,
                market=self.config.trading.market,
                spread_percentage=self.config.trading.spread_percentage,
                order_max_age_minutes=self.config.trading.order_max_age_minutes,
            )
            
            self.risk_manager = RiskManager(
                stop_loss_pct=self.config.risk.stop_loss_percentage,
                take_profit_pct=self.config.risk.take_profit_percentage,
                max_position_size=float(self.config.risk.max_position_size),
                max_leverage=self.config.risk.max_leverage,
            )
            
            # Fetch initial data
            await self.market_data.update()
            await self.position_manager.update()
            await self._check_balance()
            
            logger.info("[OK] Initialization complete")
            return True
            
        except Exception as e:
            logger.error(f"Initialization failed: {e}")
            return False
    
    async def _check_balance(self) -> None:
        """Check and log account balance."""
        try:
            response = await self.trading_client.account.get_balance()
            balance = response.data
            logger.info(f"Account Balance: ${balance.balance}")
            logger.info(f"Available for Trade: ${balance.available_for_trade}")
            logger.info(f"Equity: ${balance.equity}")

            if Decimal(str(balance.available_for_trade)) < 100:
                logger.warning("[WARN] Low balance! Available for trade < $100")

        except Exception as e:
            logger.error(f"Error checking balance: {e}")
    
    async def _set_leverage_with_fallback(self):
        """Set leverage with fallback to lower values if the requested leverage is too high."""
        target_leverage = self.config.risk.max_leverage
        
        # Try decreasing leverage values until one works
        leverage_options = [target_leverage]
        if target_leverage > 20:
            leverage_options.extend([20, 15, 10, 5])
        elif target_leverage > 10:
            leverage_options.extend([10, 5])
        elif target_leverage > 5:
            leverage_options.extend([5])
        
        for leverage in leverage_options:
            try:
                leverage_response = await self.trading_client.account.update_leverage(
                    market_name=self.config.trading.market,
                    leverage=str(leverage)
                )
                logger.info(f"[OK] Leverage set to {leverage}x for {self.config.trading.market}")
                # Update config with actual leverage used
                self.config.risk.max_leverage = leverage
                return
            except Exception as e:
                error_msg = str(e).lower()
                if "leverage exceeds max leverage" in error_msg or "code 1050" in error_msg:
                    logger.warning(f"Leverage {leverage}x not allowed, trying lower value...")
                    continue
                else:
                    logger.error(f"Failed to set leverage {leverage}x: {e}")
                    break
        
        logger.warning(f"Could not set leverage to desired value of {target_leverage}x, using fallback logic")
    
    async def _manage_position_risk(self) -> bool:
        """
        Check position risk and close if needed.
        
        Returns:
            True if position was closed
        """
        if not self.position_manager.has_position:
            return False
        
        market_price = self.market_data.market_price
        if not market_price:
            return False
        
        pnl = self.position_manager.get_pnl_percentage(market_price)
        if pnl is None:
            return False
        
        logger.info(f"Position PnL: {pnl:.2f}%")
        
        action = self.risk_manager.check_position_risk(pnl)
        
        if action in (RiskAction.STOP_LOSS, RiskAction.TAKE_PROFIT):
            await self._close_position(action.value)
            return True

        return False

    async def _close_position(self, reason: str) -> None:
        """Close current position."""
        if not self.position_manager.has_position:
            return

        position = self.position_manager.current_position
        close_side = OrderSide.SELL if position.side == "LONG" else OrderSide.BUY

        market_price = await self.market_data.get_price(refresh=True)
        price = await self.order_manager.calculate_optimal_price(
            side=close_side,
            market_price=market_price,
            aggressive=True,
        )

        logger.info(f"Closing position: {reason}")

        await self.order_manager.place_order(
            side=close_side,
            size=position.size,
            price=price,
            post_only=False,
            reduce_only=True,
            expire_minutes=5,
        )

        await asyncio.sleep(2)
        await self.position_manager.update()

    async def _execute_strategy(self, strategy: TradingStrategy) -> None:
        """Execute a single strategy."""
        if not strategy.enabled:
            return

        market_price = self.market_data.market_price
        if not market_price:
            return

        signal = await strategy.evaluate(
            market_price=market_price,
            position_side=self.position_manager.position_side,
            position_size=self.position_manager.position_size,
        )

        if not signal:
            return

        # Get current balance to calculate available funds
        try:
            balance_response = await self.trading_client.account.get_balance()
            available_balance = Decimal(str(balance_response.data.available_for_trade))
        except Exception as e:
            logger.error(f"Error fetching balance for size calculation: {e}")
            available_balance = Decimal("0")  # Use 0 if unable to fetch balance
        
        # Calculate size
        size = strategy.calculate_size(
            signal=signal,
            available_balance=available_balance,
            max_size=self.config.trading.max_trade_size,
        )

        # Validate with risk manager
        size = self.risk_manager.validate_order_size(
            order_size=size,
            current_position_size=self.position_manager.position_size,
        )

        if size <= 0:
            return

        # Round to precision
        size = round(size, self.market_data.quantity_precision)

        # Calculate price
        price = await self.order_manager.calculate_optimal_price(
            side=signal.to_order_side(),
            market_price=market_price,
            aggressive=(signal.strength > 0.7),
        )

        # Calculate TP/SL prices from config percentages
        # Only for directional trades (not volume generation) when opening new position
        take_profit_price = None
        stop_loss_price = None
        
        # Determine if TP/SL should be applied based on strategy type and config
        should_apply_tp_sl = False
        
        if strategy.name == "VolumeGeneration":
            # For volume generation, check the config switch
            should_apply_tp_sl = self.config.strategy.volume_generation_with_tp_sl and not self.position_manager.has_position
        else:
            # For other strategies (like trend following), apply TP/SL if no existing position
            should_apply_tp_sl = not self.position_manager.has_position
        
        if should_apply_tp_sl:
            # Determine position side from signal
            position_side = "LONG" if signal.is_buy else "SHORT"
            
            # Get percentages from config (loaded from .env)
            tp_pct = Decimal(str(self.config.risk.take_profit_percentage))  # e.g., 3.0
            sl_pct = Decimal(str(self.config.risk.stop_loss_percentage))    # e.g., 2.0
            leverage = self.config.risk.max_leverage
            
            # Calculate actual TP/SL prices using percentages and leverage
            take_profit_price, stop_loss_price = self.order_manager.calculate_tp_sl_prices(
                entry_price=price,
                side=position_side,
                take_profit_pct=tp_pct,  # From .env via config
                stop_loss_pct=sl_pct,    # From .env via config
                leverage=leverage,       # Consider leverage in calculation
            )
            
            logger.info(
                f"TP/SL from config: TP={self.config.risk.take_profit_percentage}%, "
                f"SL={self.config.risk.stop_loss_percentage}%, Leverage={leverage}x"
            )

        logger.info(f"Strategy '{strategy.name}': {signal.reason}")

        # Attempt to place the order
        try:
            await self.order_manager.place_order(
                side=signal.to_order_side(),
                size=size,
                price=price,
                post_only=self.config.trading.use_maker_orders,
                expire_minutes=60,
                take_profit_price=take_profit_price,
                stop_loss_price=stop_loss_price,
                tp_sl_type=OrderTpslType.ORDER if (take_profit_price or stop_loss_price) else None,
            )
        except Exception as e:
            error_msg = str(e).lower()
            # Check if the error is due to position limit/exceeding available balance
            if "order cost exceeds available balance" in error_msg or "code 1140" in error_msg:
                logger.warning(f"Order placement failed due to position limit: {e}")
                
                # If position reduction is enabled, try to reduce position to free up margin
                if self.config.strategy.enable_position_reduction_on_limit:
                    logger.info("Attempting position reduction to free up margin...")
                    await self._reduce_position_to_free_margin()
                    
                    # Retry the original order after reducing position
                    try:
                        await self.order_manager.place_order(
                            side=signal.to_order_side(),
                            size=size,
                            price=price,
                            post_only=self.config.trading.use_maker_orders,
                            expire_minutes=60,
                            take_profit_price=take_profit_price,
                            stop_loss_price=stop_loss_price,
                            tp_sl_type=OrderTpslType.ORDER if (take_profit_price or stop_loss_price) else None,
                        )
                        logger.info("Original order placed successfully after position reduction")
                    except Exception as retry_e:
                        logger.error(f"Failed to place order after position reduction: {retry_e}")
                else:
                    logger.info("Position reduction disabled, skipping...")
            else:
                # Re-raise the exception if it's not the specific error we want to handle
                raise e

    async def _reduce_position_to_free_margin(self):
        """Reduce current position by placing a market order in opposite direction."""
        if not self.position_manager.has_position:
            logger.info("No position to reduce")
            return
        
        current_position = self.position_manager.current_position
        logger.info(f"Reducing position: {current_position.side} {current_position.size}")
        
        try:
            # Determine the side of the order to reduce position
            from x10.perpetual.orders import OrderSide
            reduction_side = OrderSide.SELL if current_position.side == "LONG" else OrderSide.BUY
            
            # Get current market price
            market_price = await self.market_data.get_price(refresh=True)
            
            # Reduce half of the current position to avoid over-reduction
            reduction_size = current_position.size / Decimal("2")
            
            logger.info(f"Placing market order to reduce position: {reduction_side.name} {reduction_size}")
            
            # Place market order to reduce position
            await self.order_manager.place_order(
                side=reduction_side,
                size=reduction_size,
                price=market_price,
                post_only=False,  # Allow market order
                reduce_only=True,  # Only reduce existing position
                expire_minutes=5,  # Short expiration for market order
            )
            
            logger.info(f"Position reduction order placed: {reduction_side.name} {reduction_size}")
            
            # Wait a moment for the position to update
            await asyncio.sleep(1)
            await self.position_manager.update()
            
        except Exception as e:
            logger.error(f"Error reducing position: {e}")
    
    async def _input_listener(self) -> None:
        """Listen for 'q' input to gracefully shutdown."""
        loop = asyncio.get_event_loop()
        while self.is_running:
            try:
                # Run blocking input() in a thread
                user_input = await loop.run_in_executor(None, input)
                if user_input.strip().lower() == 'q':
                    logger.info("Quit command received")
                    self.is_running = False
                    self.shutdown_event.set()
                    break
            except EOFError:
                # Handle case where stdin is closed
                break
            except Exception:
                break

    def _setup_signal_handlers(self) -> None:
        """Setup signal handlers for graceful shutdown (Docker/Linux)."""
        def signal_handler(signum, frame):
            sig_name = signal.Signals(signum).name
            logger.info(f"Received {sig_name}, shutting down gracefully...")
            self.is_running = False
            self.shutdown_event.set()

        # Handle SIGTERM (docker stop) and SIGINT (Ctrl+C)
        if sys.platform != "win32":
            signal.signal(signal.SIGTERM, signal_handler)
            signal.signal(signal.SIGINT, signal_handler)
        else:
            # Windows only supports SIGINT
            signal.signal(signal.SIGINT, signal_handler)

    async def run(self) -> None:
        """Main trading loop."""
        # Setup signal handlers for Docker graceful shutdown
        self._setup_signal_handlers()
        
        # Set start time for runtime tracking
        import time
        self.start_time = time.time()
        
        # Fetch initial PnL values
        await self._fetch_initial_pnl()

        logger.info("=" * 60)
        logger.info("STARTING TRADING BOT")
        logger.info("=" * 60)
        logger.info(f"Market: {self.config.trading.market}")
        logger.info(f"Trades per hour: {self.config.trading.trades_per_hour}")
        logger.info(f"Max position: {self.config.risk.max_position_size}")
        logger.info(f"Strategies: {[s.name for s in self.strategies]}")
        logger.info("=" * 60)
        logger.info("Press 'q' + Enter to quit, or Ctrl+C")
        logger.info("=" * 60)

        self.is_running = True
        delay = 3600 / self.config.trading.trades_per_hour

        # Start input listener task
        input_task = asyncio.create_task(self._input_listener())

        try:
            while self.is_running:
                try:
                    # Update market data
                    await self.market_data.update()

                    # Check position risk
                    await self._manage_position_risk()

                    # Cancel stale orders
                    await self.order_manager.cancel_old_orders()

                    # Execute strategies
                    for strategy in self.strategies:
                        await self._execute_strategy(strategy)

                    # Update filled volume from order status
                    await self.order_manager.update_filled_volume()
                    
                    # Log stats
                    logger.info(f"Orders placed: {self.order_manager.orders_placed}")
                    logger.info(f"Filled Volume: ${self.order_manager.cumulative_filled_volume:.2f}")

                    # Wait for next trade (or quit signal)
                    logger.info(f"Next trade in {delay:.0f} seconds...")
                    try:
                        await asyncio.wait_for(self.shutdown_event.wait(), timeout=delay)
                        # Event was set - quit immediately
                    except asyncio.TimeoutError:
                        # Normal timeout - continue to next trade
                        pass

                except Exception as e:
                    logger.error(f"Error in trading loop: {e}")
                    await asyncio.sleep(60)

        except KeyboardInterrupt:
            logger.info("Bot stopped by user (Ctrl+C)")
        finally:
            self.is_running = False
            input_task.cancel()
            await self.cleanup()

    async def cleanup(self) -> None:
        """Cleanup on shutdown."""
        logger.info("Cleaning up...")
        
        import time
        
        if self.order_manager:
            await self.order_manager.cancel_all_orders()

        if self.trading_client:
            await self.trading_client.close()
        
        logger.info("Bot shutdown complete")
        
        # Calculate and display runtime statistics after cleanup
        if self.start_time:
            runtime_seconds = time.time() - self.start_time
            runtime_formatted = self._format_duration(runtime_seconds)
            
            # Get statistics from order manager
            orders_placed = getattr(self.order_manager, 'orders_placed', 0) if self.order_manager else 0
            filled_volume = getattr(self.order_manager, 'cumulative_filled_volume', 0) if self.order_manager else 0
            total_filled_orders = getattr(self.order_manager, 'total_filled_orders', 0) if self.order_manager else 0
            
            # Calculate session PnL
            final_realised_pnl, final_unrealised_pnl = await self._calculate_session_pnl()
            session_realised_pnl = final_realised_pnl - self.initial_realised_pnl
            session_unrealised_pnl = final_unrealised_pnl - self.initial_unrealised_pnl
            session_total_pnl = session_realised_pnl + session_unrealised_pnl
            
            logger.info("=" * 60)
            logger.info("BOT RUNTIME STATISTICS")
            logger.info("=" * 60)
            logger.info(f"Runtime: {runtime_formatted}")
            logger.info(f"Total Volume Filled: ${filled_volume:.2f}")
            logger.info(f"Total Orders Placed: {orders_placed}")
            logger.info(f"Total Orders Filled: {total_filled_orders}")
            logger.info(f"Session PnL: ${session_total_pnl:.2f} (Realised: ${session_realised_pnl:.2f}, Unrealised: ${session_unrealised_pnl:.2f})")
            logger.info("=" * 60)
    
    async def _fetch_initial_pnl(self):
        """Fetch initial PnL values when the bot starts."""
        try:
            # Get current positions for unrealised PnL
            positions_response = await self.trading_client.account.get_positions()
            if positions_response and positions_response.data:
                for position in positions_response.data:
                    self.initial_unrealised_pnl += Decimal(str(position.unrealised_pnl))
                    self.initial_realised_pnl += Decimal(str(position.realised_pnl))
            
            # Get position history for initial realised PnL
            history_response = await self.trading_client.account.get_positions_history(
                limit=100  # Get recent position history
            )
            if history_response and history_response.data:
                for position in history_response.data:
                    self.initial_realised_pnl += Decimal(str(position.realised_pnl))
            
            logger.info(f"Initial PnL: Unrealised=${self.initial_unrealised_pnl:.2f}, Realised=${self.initial_realised_pnl:.2f}")
        
        except Exception as e:
            logger.error(f"Error fetching initial PnL: {e}")
            # Default to 0 if unable to fetch
            self.initial_realised_pnl = Decimal("0")
            self.initial_unrealised_pnl = Decimal("0")
    
    async def _calculate_session_pnl(self) -> tuple[Decimal, Decimal]:
        """Calculate final PnL values and return (realised_pnl, unrealised_pnl)."""
        final_realised_pnl = Decimal("0")
        final_unrealised_pnl = Decimal("0")
        
        try:
            # Get current positions for final unrealised PnL
            positions_response = await self.trading_client.account.get_positions()
            if positions_response and positions_response.data:
                for position in positions_response.data:
                    final_unrealised_pnl += Decimal(str(position.unrealised_pnl))
                    final_realised_pnl += Decimal(str(position.realised_pnl))
            
            # Get position history for final realised PnL
            history_response = await self.trading_client.account.get_positions_history(
                limit=100  # Get recent position history
            )
            if history_response and history_response.data:
                for position in history_response.data:
                    final_realised_pnl += Decimal(str(position.realised_pnl))
        
        except Exception as e:
            logger.error(f"Error calculating final PnL: {e}")
            
        return final_realised_pnl, final_unrealised_pnl
    
    def _format_duration(self, seconds: float) -> str:
        """Format duration in seconds to human-readable format."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        
        if hours > 0:
            return f"{hours}h {minutes}m {secs}s"
        elif minutes > 0:
            return f"{minutes}m {secs}s"
        else:
            return f"{secs}s"

