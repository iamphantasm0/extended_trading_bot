"""
Extended Exchange Automated Trading Bot
========================================

This bot automates trading on Extended DEX (Decentralized Exchange) to:
1. Generate volume through regular trading
2. Make directional trades to minimize losses or capture profits
3. Manage positions and orders automatically

IMPORTANT: This is for educational purposes. Always test on testnet first!
Crypto trading involves significant risk. Never invest more than you can afford to lose.

Requirements:
- Python 3.10 or higher
- Extended Python SDK: pip install x10-python-trading-starknet
- python-dotenv: pip install python-dotenv (for .env file support)

Setup:
1. Copy .env.template to .env
2. Fill in your credentials in the .env file
3. Run: python extended_trading_bot.py
"""

import asyncio
import logging
import os
from decimal import Decimal
from datetime import datetime, timedelta, timezone
import random
import time
from typing import Optional, List
from dotenv import load_dotenv

from x10.perpetual.accounts import StarkPerpetualAccount
from x10.perpetual.configuration import TESTNET_CONFIG, MAINNET_CONFIG
from x10.perpetual.orders import OrderSide, OrderType
from x10.perpetual.trading_client import PerpetualTradingClient

# Load environment variables from .env file
load_dotenv()

# =============================================================================
# CONFIGURATION - NOW LOADED FROM .env FILE
# =============================================================================

# API Credentials - loaded securely from .env file
# Create a .env file from .env.template and add your credentials there
API_KEY = os.getenv("EXTENDED_API_KEY", "")
PUBLIC_KEY = os.getenv("EXTENDED_PUBLIC_KEY", "")
PRIVATE_KEY = os.getenv("EXTENDED_PRIVATE_KEY", "")
VAULT_ID = int(os.getenv("EXTENDED_VAULT_ID", "0"))

# Trading Configuration - loaded from .env with defaults
USE_TESTNET = os.getenv("USE_TESTNET", "true").lower() == "true"
MARKET = os.getenv("MARKET", "BTC-USD")

# Volume Generation Settings
VOLUME_TARGET_PER_HOUR = float(os.getenv("VOLUME_TARGET_PER_HOUR", "10000"))
MIN_TRADE_SIZE = float(os.getenv("MIN_TRADE_SIZE", "0.001"))
MAX_TRADE_SIZE = float(os.getenv("MAX_TRADE_SIZE", "0.01"))
TRADES_PER_HOUR = int(os.getenv("TRADES_PER_HOUR", "20"))

# Risk Management
MAX_POSITION_SIZE = float(os.getenv("MAX_POSITION_SIZE", "0.1"))
STOP_LOSS_PERCENTAGE = float(os.getenv("STOP_LOSS_PERCENTAGE", "2.0"))
TAKE_PROFIT_PERCENTAGE = float(os.getenv("TAKE_PROFIT_PERCENTAGE", "3.0"))
MAX_LEVERAGE = int(os.getenv("MAX_LEVERAGE", "10"))

# Trading Strategy
ENABLE_TREND_FOLLOWING = os.getenv("ENABLE_TREND_FOLLOWING", "true").lower() == "true"
ENABLE_MEAN_REVERSION = os.getenv("ENABLE_MEAN_REVERSION", "true").lower() == "true"
SPREAD_PERCENTAGE = float(os.getenv("SPREAD_PERCENTAGE", "0.1"))

# =============================================================================
# LOGGING SETUP
# =============================================================================

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('extended_bot.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


# =============================================================================
# TRADING BOT CLASS
# =============================================================================

class ExtendedTradingBot:
    """
    Automated trading bot for Extended exchange.
    
    Features:
    - Volume generation through regular trades
    - Smart order placement with spreads
    - Position management with stop loss/take profit
    - Risk management
    """
    
    def __init__(self):
        """Initialize the trading bot."""
        self.trading_client: Optional[PerpetualTradingClient] = None
        self.is_running = False
        self.current_position = None
        self.market_price = None
        self.total_volume_generated = 0
        self.trades_executed = 0
        
    async def initialize(self):
        """Initialize connection to Extended exchange."""
        try:
            logger.info("Initializing Extended Trading Bot...")
            
            # Create account object
            stark_account = StarkPerpetualAccount(
                vault=VAULT_ID,
                private_key=PRIVATE_KEY,
                public_key=PUBLIC_KEY,
                api_key=API_KEY,
            )
            
            # Choose configuration
            config = TESTNET_CONFIG if USE_TESTNET else MAINNET_CONFIG
            
            # Create trading client
            self.trading_client = PerpetualTradingClient(config, stark_account)
            
            logger.info(f"✓ Connected to Extended {'Testnet' if USE_TESTNET else 'Mainnet'}")
            
            # Get initial market data
            await self.update_market_data()
            
            # Get current position
            await self.update_position()
            
            # Get account balance
            await self.check_balance()
            
            logger.info("✓ Initialization complete")
            return True
            
        except Exception as e:
            logger.error(f"Initialization failed: {e}")
            return False
    
    async def check_balance(self):
        """Check account balance."""
        try:
            balance = await self.trading_client.account.get_balance()
            logger.info(f"Account Balance: ${balance.balance}")
            logger.info(f"Available for Trade: ${balance.availableForTrade}")
            logger.info(f"Equity: ${balance.equity}")
            
            if Decimal(balance.availableForTrade) < 100:
                logger.warning("⚠️  Low balance! Available for trade < $100")
                
        except Exception as e:
            logger.error(f"Error checking balance: {e}")
    
    async def update_market_data(self):
        """Fetch latest market data."""
        try:
            response = await self.trading_client.markets_info.get_markets(market_names=[MARKET])
            if response.data and len(response.data) > 0:
                market_data = response.data[0]
                self.market_price = Decimal(market_data.market_stats.last_price)
                
                # Update quantity precision/step info
                if hasattr(market_data, 'trading_config'):
                    self.quantity_precision = market_data.trading_config.quantity_precision
                    
                logger.info(f"Market {MARKET}: ${self.market_price}")
                
        except Exception as e:
            logger.error(f"Error updating market data: {e}")
    
    async def update_position(self):
        """Update current position information."""
        try:
            response = await self.trading_client.account.get_positions(market_names=[MARKET])
            
            if response.data and len(response.data) > 0:
                self.current_position = response.data[0]
                logger.info(f"Current Position: {self.current_position.side} "
                          f"{self.current_position.size} @ ${self.current_position.open_price}")
            else:
                self.current_position = None
                logger.info("No open position")
                
        except Exception as e:
            logger.error(f"Error updating position: {e}")
    
    async def calculate_optimal_price(self, side: OrderSide, aggressive: bool = False) -> Decimal:
        """
        Calculate optimal order price based on current market conditions.
        
        Args:
            side: BUY or SELL
            aggressive: If True, use more aggressive pricing
            
        Returns:
            Optimal price for the order
        """
        await self.update_market_data()
        
        if not self.market_price:
            raise ValueError("Market price not available")
        
        # Calculate spread
        spread = self.market_price * Decimal(SPREAD_PERCENTAGE) / Decimal(100)
        
        if aggressive:
            # Market-like orders (within 0.5% of market price)
            spread = spread / Decimal(2)
        
        if side == OrderSide.BUY:
            # Buy below market price
            price = self.market_price - spread
        else:
            # Sell above market price
            price = self.market_price + spread
        
        return price.quantize(Decimal('0.01'))
    
    async def place_volume_trade(self):
        """
        Place a trade primarily for volume generation.
        Uses small sizes and aims to minimize directional risk.
        """
        try:
            # Randomly choose side (or use strategy)
            side = random.choice([OrderSide.BUY, OrderSide.SELL])
            
            # Calculate trade size
            size = Decimal(str(random.uniform(MIN_TRADE_SIZE, MAX_TRADE_SIZE)))
            size = round(size, self.quantity_precision)
            
            # Calculate price
            price = await self.calculate_optimal_price(side, aggressive=False)
            
            # Calculate expiry (1 hour from now)
            expire_time = datetime.now(timezone.utc) + timedelta(hours=1)
            
            logger.info(f"Placing volume trade: {side.name} {size} {MARKET} @ ${price}")
            
            # Place order
            response = await self.trading_client.place_order(
                market_name=MARKET,
                amount_of_synthetic=size,
                price=price,
                side=side,
                reduce_only=False,
                post_only=True,  # Only place orders that add liquidity
                expire_time=expire_time
            )
            
            order = response.data
            
            self.trades_executed += 1
            trade_value = size * price
            self.total_volume_generated += float(trade_value)
            
            logger.info(f"✓ Order placed: ID {order.id}")
            logger.info(f"Total volume generated: ${self.total_volume_generated:.2f}")
            
            return order
            
        except Exception as e:
            logger.error(f"Error placing volume trade: {e}")
            return None
    
    async def place_directional_trade(self, side: OrderSide, reason: str):
        """
        Place a directional trade based on strategy signal.
        
        Args:
            side: BUY or SELL
            reason: Reason for the trade (for logging)
        """
        try:
            # Calculate position size
            size = Decimal(str(random.uniform(MIN_TRADE_SIZE, MAX_TRADE_SIZE)))
            size = round(size, self.quantity_precision)
            
            # Use more aggressive pricing for directional trades
            price = await self.calculate_optimal_price(side, aggressive=True)
            
            # Calculate expiry (30 minutes for directional trades)
            expire_time = datetime.now(timezone.utc) + timedelta(minutes=30)
            
            logger.info(f"Placing directional trade: {side.name} {size} {MARKET} @ ${price}")
            logger.info(f"Reason: {reason}")
            
            # Place order
            response = await self.trading_client.place_order(
                market_name=MARKET,
                amount_of_synthetic=size,
                price=price,
                side=side,
                reduce_only=False,
                post_only=False,  # Can take liquidity
                expire_time=expire_time
            )
            
            order = response.data
            
            logger.info(f"✓ Directional order placed: ID {order.id}")
            
            return order
            
        except Exception as e:
            logger.error(f"Error placing directional trade: {e}")
            return None
    
    async def manage_position(self):
        """
        Manage existing position with stop loss and take profit.
        """
        try:
            await self.update_position()
            
            if not self.current_position:
                return
            
            position_size = Decimal(self.current_position.size)
            entry_price = Decimal(self.current_position.open_price)
            current_price = self.market_price
            
            # Calculate PnL percentage
            if self.current_position.side == "LONG":
                pnl_pct = ((current_price - entry_price) / entry_price) * 100
            else:
                pnl_pct = ((entry_price - current_price) / entry_price) * 100
            
            logger.info(f"Position PnL: {pnl_pct:.2f}%")
            
            # Check stop loss
            if pnl_pct <= -STOP_LOSS_PERCENTAGE:
                logger.warning(f"⚠️  Stop loss triggered at {pnl_pct:.2f}%")
                await self.close_position("Stop Loss")
                return
            
            # Check take profit
            if pnl_pct >= TAKE_PROFIT_PERCENTAGE:
                logger.info(f"✓ Take profit triggered at {pnl_pct:.2f}%")
                await self.close_position("Take Profit")
                return
            
        except Exception as e:
            logger.error(f"Error managing position: {e}")
    
    async def close_position(self, reason: str):
        """
        Close current position.
        
        Args:
            reason: Reason for closing (for logging)
        """
        try:
            if not self.current_position:
                logger.info("No position to close")
                return
            
            # Determine opposite side
            close_side = OrderSide.SELL if self.current_position.side == "LONG" else OrderSide.BUY
            
            position_size = Decimal(self.current_position.size)
            
            # Use aggressive pricing to ensure fill
            price = await self.calculate_optimal_price(close_side, aggressive=True)
            
            expiry_time = datetime.now(timezone.utc) + timedelta(minutes=5)
            
            logger.info(f"Closing position: {reason}")
            logger.info(f"Placing {close_side.name} order for {position_size}")
            
            response = await self.trading_client.place_order(
                market_name=MARKET,
                amount_of_synthetic=position_size,
                price=price,
                side=close_side,
                reduce_only=True,  # Only close existing position
                post_only=False,
                expire_time=expiry_time
            )
            
            order = response.data
            
            logger.info(f"✓ Position close order placed: ID {order.id}")
            
            # Update position
            await asyncio.sleep(2)
            await self.update_position()
            
        except Exception as e:
            logger.error(f"Error closing position: {e}")
    
    async def cancel_old_orders(self):
        """Cancel old unfilled orders."""
        try:
            response = await self.trading_client.account.get_open_orders(
                market_names=[MARKET]
            )
            
            if not response.data:
                return
            
            current_time = time.time() * 1000
            orders_to_cancel = []
            
            for order in response.data:
                # Cancel orders older than 15 minutes
                if current_time - order.created_time > 15 * 60 * 1000:
                    orders_to_cancel.append(order.id)
            
            if orders_to_cancel:
                logger.info(f"Canceling {len(orders_to_cancel)} old orders")
                await self.trading_client.orders.mass_cancel(order_ids=orders_to_cancel)
                
        except Exception as e:
            logger.error(f"Error canceling old orders: {e}")
    
    async def run_trading_loop(self):
        """Main trading loop."""
        logger.info("=" * 60)
        logger.info("STARTING TRADING BOT")
        logger.info("=" * 60)
        logger.info(f"Market: {MARKET}")
        logger.info(f"Volume target: ${VOLUME_TARGET_PER_HOUR}/hour")
        logger.info(f"Trades per hour: {TRADES_PER_HOUR}")
        logger.info(f"Max position: {MAX_POSITION_SIZE}")
        logger.info("=" * 60)
        
        self.is_running = True
        
        # Calculate delay between trades
        delay_between_trades = 3600 / TRADES_PER_HOUR  # seconds
        
        try:
            while self.is_running:
                try:
                    # 1. Update market data
                    await self.update_market_data()
                    
                    # 2. Manage existing position
                    await self.manage_position()
                    
                    # 3. Cancel old orders
                    await self.cancel_old_orders()
                    
                    # 4. Place volume trade
                    await self.place_volume_trade()
                    
                    # 5. Occasionally place directional trades
                    if random.random() < 0.3:  # 30% chance
                        # Simple momentum strategy
                        if ENABLE_TREND_FOLLOWING:
                            # This is a placeholder - implement your own strategy
                            side = random.choice([OrderSide.BUY, OrderSide.SELL])
                            await self.place_directional_trade(
                                side, 
                                "Trend following signal"
                            )
                    
                    # 6. Log stats
                    logger.info(f"Trades executed: {self.trades_executed}")
                    logger.info(f"Volume generated: ${self.total_volume_generated:.2f}")
                    
                    # Wait before next trade
                    logger.info(f"Waiting {delay_between_trades:.0f} seconds until next trade...")
                    await asyncio.sleep(delay_between_trades)
                    
                except Exception as e:
                    logger.error(f"Error in trading loop iteration: {e}")
                    await asyncio.sleep(60)  # Wait 1 minute on error
                    
        except KeyboardInterrupt:
            logger.info("Bot stopped by user")
        finally:
            self.is_running = False
            await self.cleanup()
    
    async def cleanup(self):
        """Cleanup resources and close positions if needed."""
        logger.info("Cleaning up...")
        
        # Optionally close all positions
        # await self.close_position("Bot shutdown")
        
        # Cancel all open orders
        try:
            await self.trading_client.orders.mass_cancel_all()
            logger.info("✓ All orders cancelled")
        except Exception as e:
            logger.error(f"Error canceling orders: {e}")
        
        logger.info("Bot shutdown complete")


# =============================================================================
# MAIN FUNCTION
# =============================================================================

async def main():
    """Main entry point."""
    
    # Validate configuration
    if not API_KEY or not PUBLIC_KEY or not PRIVATE_KEY:
        print("\n" + "=" * 60)
        print("ERROR: Missing API credentials!")
        print("=" * 60)
        print("\nPlease set up your .env file:")
        print("1. Copy .env.template to .env")
        print("2. Edit .env and add your credentials:")
        print("   - EXTENDED_API_KEY")
        print("   - EXTENDED_PUBLIC_KEY")
        print("   - EXTENDED_PRIVATE_KEY")
        print("   - EXTENDED_VAULT_ID")
        print("\nGet credentials from: https://app.extended.exchange/api-management")
        print("=" * 60 + "\n")
        return
    
    if VAULT_ID == 0:
        print("\n" + "=" * 60)
        print("WARNING: VAULT_ID is set to 0")
        print("=" * 60)
        print("\nPlease verify your VAULT_ID in the .env file.")
        print("If 0 is correct, you can ignore this warning.")
        print("=" * 60 + "\n")
    
    # Create bot instance
    bot = ExtendedTradingBot()
    
    # Initialize
    if not await bot.initialize():
        logger.error("Failed to initialize bot. Exiting.")
        return
    
    # Run trading loop
    await bot.run_trading_loop()


if __name__ == "__main__":
    # Run the bot
    asyncio.run(main())
