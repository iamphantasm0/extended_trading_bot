"""
Market Data Service
===================

Handles fetching and caching market data.
"""

from decimal import Decimal
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from x10.perpetual.trading_client import PerpetualTradingClient

from ..utils import get_logger

logger = get_logger(__name__)


class MarketDataService:
    """
    Manages market data fetching and caching.
    
    Responsibilities:
    - Fetch current market price
    - Cache market configuration
    - Provide price/quantity precision info
    """
    
    def __init__(
        self,
        trading_client: "PerpetualTradingClient",
        market: str,
    ):
        self.trading_client = trading_client
        self.market = market
        
        # Cached data
        self.last_price: Optional[Decimal] = None
        self.quantity_precision: int = 3
        self.price_precision: int = 2
        self._market_data = None
    
    @property
    def market_price(self) -> Optional[Decimal]:
        """Get the last known market price."""
        return self.last_price
    
    async def update(self) -> Optional[Decimal]:
        """
        Fetch latest market data from exchange.
        
        Returns:
            Current market price or None on error
        """
        try:
            response = await self.trading_client.markets_info.get_markets(
                market_names=[self.market]
            )
            
            if response.data and len(response.data) > 0:
                market_data = response.data[0]
                self._market_data = market_data
                self.last_price = Decimal(market_data.market_stats.last_price)
                
                # Update precision info if available
                if hasattr(market_data, 'trading_config'):
                    self.quantity_precision = market_data.trading_config.quantity_precision
                    self.price_precision = market_data.trading_config.price_precision
                
                logger.info(f"Market {self.market}: ${self.last_price}")
                return self.last_price
            
            return None
            
        except Exception as e:
            logger.error(f"Error updating market data: {e}")
            return self.last_price
    
    async def get_price(self, refresh: bool = False) -> Optional[Decimal]:
        """
        Get current market price.
        
        Args:
            refresh: If True, fetch fresh data from exchange
            
        Returns:
            Current market price
        """
        if refresh or self.last_price is None:
            await self.update()
        return self.last_price

