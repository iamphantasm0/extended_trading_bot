"""
Pytest Configuration and Fixtures
==================================

Shared fixtures for all tests.
"""

import pytest
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

from src.config import BotConfig, APIConfig, TradingConfig, RiskConfig, StrategyConfig


@pytest.fixture
def mock_trading_client():
    """Create a mock trading client."""
    client = MagicMock()
    client.orders = AsyncMock()
    client.account = AsyncMock()
    client.markets = AsyncMock()
    return client


@pytest.fixture
def sample_config():
    """Create a sample bot configuration for testing."""
    return BotConfig(
        api=APIConfig(
            api_key="test_api_key",
            public_key="test_public_key",
            private_key="test_private_key",
            vault_id=12345,
            use_testnet=True,
        ),
        trading=TradingConfig(
            market="BTC-USD",
            min_trade_size=Decimal("0.001"),
            max_trade_size=Decimal("0.01"),
            trades_per_hour=20,
            volume_target_per_hour=10000.0,
            spread_percentage=0.1,
        ),
        risk=RiskConfig(
            max_position_size=Decimal("0.1"),
            stop_loss_percentage=2.0,
            take_profit_percentage=3.0,
            max_leverage=10,
        ),
        strategy=StrategyConfig(
            enable_trend_following=True,
            enable_mean_reversion=True,
            enable_volume_generation=True,
        ),
    )


@pytest.fixture
def mock_position():
    """Create a mock position object."""
    position = MagicMock()
    position.side = "LONG"
    position.size = Decimal("0.05")
    position.avgEntryPrice = "50000.00"
    return position


@pytest.fixture
def mock_order():
    """Create a mock order object."""
    order = MagicMock()
    order.id = "order_123"
    order.side = "BUY"
    order.size = "0.01"
    order.price = "50000.00"
    order.status = "OPEN"
    return order

