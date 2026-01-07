"""
Configuration
=============

Dataclass-based configuration loaded from environment variables.
"""

import os
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Optional

from dotenv import load_dotenv


@dataclass
class APIConfig:
    """API credentials configuration."""
    api_key: str
    public_key: str
    private_key: str
    vault_id: int
    use_testnet: bool = True


@dataclass
class TradingConfig:
    """Trading parameters configuration."""
    market: str = "BTC-USD"
    min_trade_size: Decimal = field(default_factory=lambda: Decimal("0.001"))
    max_trade_size: Decimal = field(default_factory=lambda: Decimal("0.01"))
    trades_per_hour: int = 20
    volume_target_per_hour: float = 10000.0
    spread_percentage: float = 0.1
    order_max_age_minutes: int = 15
    use_maker_orders: bool = True


@dataclass
class RiskConfig:
    """Risk management configuration."""
    max_position_size: Decimal = field(default_factory=lambda: Decimal("0.1"))
    stop_loss_percentage: float = 2.0
    take_profit_percentage: float = 3.0
    max_leverage: int = 10


@dataclass
class StrategyConfig:
    """Trading strategy configuration."""
    enable_trend_following: bool = True
    enable_mean_reversion: bool = True
    enable_volume_generation: bool = True
    volume_generation_with_tp_sl: bool = False
    enable_position_reduction_on_limit: bool = False


@dataclass
class BotConfig:
    """Complete bot configuration."""
    api: APIConfig
    trading: TradingConfig
    risk: RiskConfig
    strategy: StrategyConfig
    
    @classmethod
    def from_env(cls, env_file: Optional[str] = None) -> "BotConfig":
        """
        Load configuration from environment variables.
        
        Args:
            env_file: Path to .env file (optional)
            
        Returns:
            BotConfig instance
        """
        if env_file:
            load_dotenv(env_file)
        else:
            load_dotenv()
        
        api = APIConfig(
            api_key=os.getenv("EXTENDED_API_KEY", ""),
            public_key=os.getenv("EXTENDED_PUBLIC_KEY", ""),
            private_key=os.getenv("EXTENDED_PRIVATE_KEY", ""),
            vault_id=int(os.getenv("EXTENDED_VAULT_ID", "0")),
            use_testnet=os.getenv("USE_TESTNET", "true").lower() == "true",
        )
        
        trading = TradingConfig(
            market=os.getenv("MARKET", "BTC-USD"),
            min_trade_size=Decimal(os.getenv("MIN_TRADE_SIZE", "0.001")),
            max_trade_size=Decimal(os.getenv("MAX_TRADE_SIZE", "0.01")),
            trades_per_hour=int(os.getenv("TRADES_PER_HOUR", "20")),
            volume_target_per_hour=float(os.getenv("VOLUME_TARGET_PER_HOUR", "10000")),
            spread_percentage=float(os.getenv("SPREAD_PERCENTAGE", "0.1")),
            order_max_age_minutes=int(os.getenv("ORDER_MAX_AGE_MINUTES", "15")),
            use_maker_orders=os.getenv("USE_MAKER_ORDERS", "true").lower() == "true",
        )
        
        risk = RiskConfig(
            max_position_size=Decimal(os.getenv("MAX_POSITION_SIZE", "0.1")),
            stop_loss_percentage=float(os.getenv("STOP_LOSS_PERCENTAGE", "2.0")),
            take_profit_percentage=float(os.getenv("TAKE_PROFIT_PERCENTAGE", "3.0")),
            max_leverage=int(os.getenv("MAX_LEVERAGE", "10")),
        )
        
        strategy = StrategyConfig(
            enable_trend_following=os.getenv("ENABLE_TREND_FOLLOWING", "true").lower() == "true",
            enable_mean_reversion=os.getenv("ENABLE_MEAN_REVERSION", "true").lower() == "true",
            enable_volume_generation=os.getenv("ENABLE_VOLUME_GENERATION", "true").lower() == "true",
            volume_generation_with_tp_sl=os.getenv("VOLUME_GENERATION_WITH_TP_SL", "false").lower() == "true",
            enable_position_reduction_on_limit=os.getenv("ENABLE_POSITION_REDUCTION_ON_LIMIT", "false").lower() == "true",
        )
        
        return cls(api=api, trading=trading, risk=risk, strategy=strategy)
    
    def validate(self) -> list[str]:
        """
        Validate configuration.
        
        Returns:
            List of validation errors (empty if valid)
        """
        errors = []
        
        if not self.api.api_key:
            errors.append("Missing EXTENDED_API_KEY")
        if not self.api.public_key:
            errors.append("Missing EXTENDED_PUBLIC_KEY")
        if not self.api.private_key:
            errors.append("Missing EXTENDED_PRIVATE_KEY")
        
        if self.trading.min_trade_size <= 0:
            errors.append("MIN_TRADE_SIZE must be positive")
        if self.trading.max_trade_size < self.trading.min_trade_size:
            errors.append("MAX_TRADE_SIZE must be >= MIN_TRADE_SIZE")
        
        if self.risk.stop_loss_percentage <= 0:
            errors.append("STOP_LOSS_PERCENTAGE must be positive")
        if self.risk.take_profit_percentage <= 0:
            errors.append("TAKE_PROFIT_PERCENTAGE must be positive")
        
        return errors

