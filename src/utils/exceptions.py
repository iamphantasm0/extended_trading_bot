"""
Custom Exceptions
=================

Custom exception classes for the trading bot.
"""


class TradingBotError(Exception):
    """Base exception for all trading bot errors."""
    
    def __init__(self, message: str, details: dict = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}
    
    def __str__(self) -> str:
        if self.details:
            return f"{self.message} | Details: {self.details}"
        return self.message


class ConfigError(TradingBotError):
    """Raised when there's a configuration error."""
    pass


class OrderError(TradingBotError):
    """Raised when there's an error with order operations."""
    
    def __init__(
        self,
        message: str,
        order_id: str = None,
        side: str = None,
        size: str = None,
        price: str = None,
    ):
        details = {}
        if order_id:
            details["order_id"] = order_id
        if side:
            details["side"] = side
        if size:
            details["size"] = size
        if price:
            details["price"] = price
        
        super().__init__(message, details)


class PositionError(TradingBotError):
    """Raised when there's an error with position operations."""
    
    def __init__(
        self,
        message: str,
        market: str = None,
        position_side: str = None,
        position_size: str = None,
    ):
        details = {}
        if market:
            details["market"] = market
        if position_side:
            details["position_side"] = position_side
        if position_size:
            details["position_size"] = position_size
        
        super().__init__(message, details)


class RiskLimitError(TradingBotError):
    """Raised when a risk limit is exceeded."""
    
    def __init__(
        self,
        message: str,
        limit_type: str = None,
        current_value: str = None,
        limit_value: str = None,
    ):
        details = {}
        if limit_type:
            details["limit_type"] = limit_type
        if current_value:
            details["current_value"] = current_value
        if limit_value:
            details["limit_value"] = limit_value
        
        super().__init__(message, details)


class ConnectionError(TradingBotError):
    """Raised when there's a connection error with the exchange."""
    pass


class InsufficientBalanceError(TradingBotError):
    """Raised when there's insufficient balance for an operation."""
    
    def __init__(
        self,
        message: str,
        required: str = None,
        available: str = None,
    ):
        details = {}
        if required:
            details["required"] = required
        if available:
            details["available"] = available
        
        super().__init__(message, details)

