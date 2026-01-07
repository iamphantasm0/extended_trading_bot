#!/usr/bin/env python3
"""
Extended Trading Bot - Main Entry Point
========================================

Usage:
    python main.py

Make sure to configure your .env file before running.
"""

import asyncio
import sys

from src.config import BotConfig
from src.bot import TradingBot
from src.strategies import VolumeStrategy, TrendFollowingStrategy
from src.utils import setup_logging, get_logger


def create_strategies(config: BotConfig) -> list:
    """Create trading strategies based on configuration."""
    strategies = []
    
    # Always add volume generation
    if config.strategy.enable_volume_generation:
        strategies.append(VolumeStrategy(
            min_size=float(config.trading.min_trade_size),
            max_size=float(config.trading.max_trade_size),
        ))
    
    # Add trend following if enabled
    if config.strategy.enable_trend_following:
        strategies.append(TrendFollowingStrategy(
            min_size=float(config.trading.min_trade_size),
            max_size=float(config.trading.max_trade_size),
        ))
    
    return strategies


def print_banner():
    """Print startup banner."""
    print()
    print("=" * 60)
    print("  EXTENDED TRADING BOT".center(60))
    print("  Automated Trading for Extended DEX".center(60))
    print("=" * 60)
    print()


def print_config_error():
    """Print configuration error message."""
    print()
    print("=" * 60)
    print("ERROR: Missing API credentials!")
    print("=" * 60)
    print()
    print("Please set up your .env file:")
    print("1. Copy .env.template to .env")
    print("2. Edit .env and add your credentials:")
    print("   - EXTENDED_API_KEY")
    print("   - EXTENDED_PUBLIC_KEY")
    print("   - EXTENDED_PRIVATE_KEY")
    print("   - EXTENDED_VAULT_ID")
    print()
    print("Get credentials from: https://app.extended.exchange/api-management")
    print("=" * 60)
    print()


async def main():
    """Main entry point."""
    print_banner()
    
    # Setup logging
    setup_logging()
    logger = get_logger(__name__)
    
    # Load configuration
    logger.info("Loading configuration...")
    config = BotConfig.from_env()
    
    # Validate configuration
    errors = config.validate()
    if errors:
        print_config_error()
        for error in errors:
            logger.error(f"  - {error}")
        sys.exit(1)
    
    # Warn if vault ID is 0
    if config.api.vault_id == 0:
        print()
        print("=" * 60)
        print("WARNING: VAULT_ID is set to 0")
        print("=" * 60)
        print("Please verify your VAULT_ID in the .env file.")
        print("If 0 is correct, you can ignore this warning.")
        print("=" * 60)
        print()
    
    # Create strategies
    strategies = create_strategies(config)
    
    if not strategies:
        logger.error("No strategies enabled! Enable at least one in .env")
        sys.exit(1)
    
    logger.info(f"Loaded {len(strategies)} strategies: {[s.name for s in strategies]}")
    
    # Create and initialize bot
    bot = TradingBot(config=config, strategies=strategies)
    
    if not await bot.initialize():
        logger.error("Failed to initialize bot. Exiting.")
        sys.exit(1)
    
    # Run bot
    await bot.run()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nBot stopped by user.")
    except Exception as e:
        print(f"\nFatal error: {e}")
        sys.exit(1)

