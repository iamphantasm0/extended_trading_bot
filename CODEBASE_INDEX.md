# Extended Trading Bot - Codebase Index

> Complete reference guide to the codebase structure, components, and functionality.

## 📋 Table of Contents

1. [Overview](#overview)
2. [Project Structure](#project-structure)
3. [Core Components](#core-components)
4. [Trading Module](#trading-module)
5. [Risk Management](#risk-management)
6. [Trading Strategies](#trading-strategies)
7. [Configuration System](#configuration-system)
8. [Utilities](#utilities)
9. [Entry Points](#entry-points)
10. [Docker & Deployment](#docker--deployment)
11. [Data Flow](#data-flow)
12. [Key Dependencies](#key-dependencies)

---

## Overview

**Extended Trading Bot** is an automated trading system for the Extended (formerly x10) perpetual DEX. It combines:

- **Volume Generation**: Random buy/sell orders to generate trading volume
- **Trend Following**: Momentum-based directional trading
- **Risk Management**: Automatic stop-loss, take-profit, and position limits
- **Order Management**: Smart order placement with configurable spreads

### Key Technologies

- **Language**: Python 3.10+
- **SDK**: `x10-python-trading-starknet` (v0.0.17+)
- **Architecture**: Async/await with asyncio
- **Configuration**: Environment variables via `.env`
- **Deployment**: Docker/Compose support

---

## Project Structure

```
extended_trading_bot/
├── main.py                          # Entry point
├── Dockerfile                       # Docker image definition
├── docker-compose.yml               # Docker Compose config
├── pyproject.toml                   # Project metadata & tool configs
├── requirements.txt                 # Python dependencies
├── README.md                        # User documentation
├── ARCHITECTURE.md                  # Technical architecture guide
├── SECURITY.md                      # Security guidelines
│
├── src/                             # Source code
│   ├── __init__.py
│   ├── bot.py                       # Main bot coordinator
│   ├── config.py                    # Configuration management
│   │
│   ├── trading/                     # Trading operations
│   │   ├── __init__.py
│   │   ├── order_manager.py         # Order placement & cancellation
│   │   ├── position_manager.py      # Position tracking
│   │   └── market_data.py           # Market price fetching
│   │
│   ├── risk/                        # Risk management
│   │   ├── __init__.py
│   │   └── risk_manager.py          # Stop-loss, take-profit, limits
│   │
│   ├── strategies/                  # Trading strategies
│   │   ├── __init__.py
│   │   ├── base.py                  # Abstract strategy base class
│   │   ├── volume_strategy.py       # Volume generation strategy
│   │   └── trend_following.py       # Trend following strategy
│   │
│   └── utils/                       # Utilities
│       ├── __init__.py
│       ├── logging.py               # Logging configuration
│       └── exceptions.py            # Custom exceptions
│
└── tests/                           # Unit tests
    ├── __init__.py
    └── conftest.py                  # Pytest fixtures
```

---

## Core Components

### 1. `main.py` - Entry Point

**Purpose**: Initialize and run the trading bot.

**Key Functions**:
- `main()`: Async entry point that:
  1. Loads configuration from `.env`
  2. Validates credentials
  3. Creates strategies
  4. Initializes `TradingBot`
  5. Starts trading loop

**Flow**:
```python
main() → BotConfig.from_env() → create_strategies() → TradingBot() → bot.run()
```

---

### 2. `src/bot.py` - TradingBot

**Purpose**: Main coordinator that orchestrates all components.

**Class**: `TradingBot`

**Key Responsibilities**:
- Initialize all components (client, managers, strategies)
- Run main trading loop
- Handle graceful shutdown (SIGTERM/SIGINT)
- Coordinate strategy execution
- Monitor position risk

**Key Methods**:

| Method | Purpose |
|--------|---------|
| `initialize()` | Connect to exchange, init all components |
| `run()` | Main trading loop (async) |
| `_execute_strategy()` | Execute a single strategy |
| `_manage_position_risk()` | Check stop-loss/take-profit |
| `_close_position()` | Close current position |
| `cleanup()` | Cancel orders, close connections |

**Trading Loop** (every `3600 / trades_per_hour` seconds):
1. Update market price
2. Check position risk (stop-loss/take-profit)
3. Cancel stale orders (>15 min old)
4. Execute all enabled strategies
5. Log statistics
6. Wait for next iteration or quit signal

**Shutdown Handling**:
- Listens for `q` + Enter (interactive)
- Handles SIGTERM (Docker stop)
- Handles SIGINT (Ctrl+C)
- Cancels all orders on exit

---

### 3. `src/config.py` - Configuration

**Purpose**: Centralized configuration management from environment variables.

**Classes**:

#### `APIConfig`
- `api_key`, `public_key`, `private_key`, `vault_id`
- `use_testnet` (bool)

#### `TradingConfig`
- `market` (default: "BTC-USD")
- `min_trade_size`, `max_trade_size` (Decimal)
- `trades_per_hour` (default: 20)
- `volume_target_per_hour` (default: 10000.0)
- `spread_percentage` (default: 0.1)
- `order_max_age_minutes` (default: 15)

#### `RiskConfig`
- `max_position_size` (default: 0.1)
- `stop_loss_percentage` (default: 2.0)
- `take_profit_percentage` (default: 3.0)
- `max_leverage` (default: 10)

#### `StrategyConfig`
- `enable_trend_following` (default: True)
- `enable_mean_reversion` (default: True)
- `enable_volume_generation` (default: True)

#### `BotConfig`
- Contains all config classes
- `from_env()`: Load from `.env` file
- `validate()`: Check required fields and constraints

**Environment Variables**:
```
EXTENDED_API_KEY
EXTENDED_PUBLIC_KEY
EXTENDED_PRIVATE_KEY
EXTENDED_VAULT_ID
USE_TESTNET

MARKET
MIN_TRADE_SIZE
MAX_TRADE_SIZE
TRADES_PER_HOUR
VOLUME_TARGET_PER_HOUR
SPREAD_PERCENTAGE
ORDER_MAX_AGE_MINUTES

MAX_POSITION_SIZE
STOP_LOSS_PERCENTAGE
TAKE_PROFIT_PERCENTAGE
MAX_LEVERAGE

ENABLE_TREND_FOLLOWING
ENABLE_MEAN_REVERSION
```

---

## Trading Module

Located in `src/trading/`.

### 1. `order_manager.py` - OrderManager

**Purpose**: Handle order placement, cancellation, and price calculation.

**Key Methods**:

| Method | Purpose |
|--------|---------|
| `calculate_optimal_price()` | Calculate order price with spread |
| `place_order()` | Place order on exchange |
| `cancel_old_orders()` | Cancel orders older than max_age |
| `cancel_all_orders()` | Cancel all open orders |

**Price Calculation**:
```python
spread = market_price × (spread_percentage / 100)
BUY price  = market_price - spread
SELL price = market_price + spread

# Aggressive orders use spread / 2
```

**Statistics Tracking**:
- `orders_placed`: Total orders placed
- `total_volume`: Cumulative volume (size × price)

**Order Parameters**:
- `post_only`: Maker orders (0% fee)
- `reduce_only`: Only reduce existing position
- `expire_minutes`: Order expiration time

---

### 2. `position_manager.py` - PositionManager

**Purpose**: Track current position and calculate P&L.

**Classes**:
- `Position`: Represents a trading position
  - `side`: "LONG" or "SHORT"
  - `size`: Position size (Decimal)
  - `entry_price`: Entry price (Decimal)
  - `calculate_pnl_percentage()`: Calculate P&L %

**Key Methods**:

| Method | Purpose |
|--------|---------|
| `update()` | Fetch position from exchange |
| `get_pnl_percentage()` | Calculate current P&L % |

**Properties**:
- `has_position`: bool - Has open position
- `position_size`: Decimal - Current size
- `position_side`: str - "LONG"/"SHORT"/None

**P&L Calculation**:
```python
LONG:  pnl% = ((current_price - entry_price) / entry_price) × 100
SHORT: pnl% = ((entry_price - current_price) / entry_price) × 100
```

---

### 3. `market_data.py` - MarketDataService

**Purpose**: Fetch and cache market price data.

**Key Methods**:

| Method | Purpose |
|--------|---------|
| `update()` | Fetch latest price from exchange |
| `get_price()` | Get price (with optional refresh) |

**Properties**:
- `market_price`: Last known price (Decimal)
- `quantity_precision`: Decimal places for quantity
- `price_precision`: Decimal places for price

**Caching**:
- Caches last price to reduce API calls
- Updates precision info from market config

---

## Risk Management

Located in `src/risk/`.

### `risk_manager.py` - RiskManager

**Purpose**: Enforce risk limits and trigger stop-loss/take-profit.

**Class**: `RiskManager`

**Key Methods**:

| Method | Purpose |
|--------|---------|
| `check_position_risk()` | Check if position should close (stop-loss/take-profit) |
| `validate_order_size()` | Ensure order doesn't exceed position limits |
| `should_allow_new_position()` | Check if new position allowed |

**Risk Actions** (`RiskAction` enum):
- `NONE`: No action needed
- `STOP_LOSS`: Close position (loss threshold)
- `TAKE_PROFIT`: Close position (profit threshold)
- `REDUCE_POSITION`: Reduce position size

**Stop-Loss/Take-Profit Logic**:
```python
if pnl% <= -stop_loss_pct:  → STOP_LOSS
if pnl% >= take_profit_pct: → TAKE_PROFIT
```

**Position Size Validation**:
- Checks if `current_position + new_order > max_position_size`
- Reduces order size if needed
- Rejects order if max already reached

---

## Trading Strategies

Located in `src/strategies/`.

### Strategy System

All strategies inherit from `TradingStrategy` (abstract base class).

**Base Class**: `src/strategies/base.py`

**Abstract Methods**:
1. `evaluate()`: Analyze market → return `Signal` or `None`
2. `calculate_size()`: Determine order size for signal

**Signal Class**:
```python
@dataclass
class Signal:
    signal_type: SignalType  # BUY or SELL
    strength: float          # 0.0 to 1.0
    reason: str              # Human-readable reason
    suggested_size: Optional[Decimal] = None
```

**SignalType Enum**:
- `BUY`: Buy signal
- `SELL`: Sell signal

---

### 1. `volume_strategy.py` - VolumeStrategy

**Purpose**: Generate trading volume with random buy/sell orders.

**Strategy**:
- Randomly selects BUY or SELL (50/50 probability)
- Always generates a signal (for continuous volume)
- Medium strength (0.5) - not directional
- Random size within `min_size` to `max_size` range

**Use Case**: Generate volume while staying market-neutral over time.

---

### 2. `trend_following.py` - TrendFollowingStrategy

**Purpose**: Follow market momentum with directional trades.

**Strategy**:
- Maintains rolling price history (default: 10 periods)
- Calculates momentum: `(newest_price - oldest_price) / oldest_price × 100`
- Generates signals when momentum exceeds threshold (default: 0.5%)
- BUY on uptrend, SELL on downtrend
- Signal strength scales with momentum magnitude

**Parameters**:
- `lookback_periods`: Number of price points for trend (default: 10)
- `threshold_pct`: Minimum momentum to trigger (default: 0.5)

**Example**:
```
Price history: [50000, 50100, 50200, 50300, 50400]
Momentum: ((50400 - 50000) / 50000) × 100 = 0.8%
If threshold = 0.5% → BUY signal (strength ~0.8)
```

---

## Configuration System

**File**: `src/config.py`

**Loading Process**:
1. `BotConfig.from_env()` loads `.env` file
2. Parses environment variables
3. Creates nested config objects
4. `validate()` checks required fields

**Validation**:
- Checks for missing API credentials
- Validates trade size constraints
- Ensures risk parameters are positive
- Returns list of errors (empty if valid)

**Default Values**:
All config classes provide sensible defaults, but API credentials must be provided.

---

## Utilities

Located in `src/utils/`.

### 1. `logging.py`

**Purpose**: Centralized logging configuration.

**Functions**:
- `setup_logging()`: Configure logging (console + file)
- `get_logger()`: Get logger instance for module

**Features**:
- Console output (stdout)
- File output (`extended_bot.log`)
- Standard format: `%(asctime)s - %(name)s - %(levelname)s - %(message)s`
- Module-level loggers

---

### 2. `exceptions.py`

**Purpose**: Custom exception classes for better error handling.

**Exception Hierarchy**:
```
TradingBotError (base)
├── ConfigError
├── OrderError
├── PositionError
├── RiskLimitError
├── ConnectionError
└── InsufficientBalanceError
```

All exceptions include:
- `message`: Error description
- `details`: Dict with context-specific info

---

## Entry Points

### 1. `main.py`

**Execution Flow**:
```
main()
  ├─ print_banner()
  ├─ setup_logging()
  ├─ BotConfig.from_env()
  ├─ config.validate()
  ├─ create_strategies()
  ├─ TradingBot(config, strategies)
  ├─ bot.initialize()
  └─ bot.run()
```

**Error Handling**:
- Config validation errors → print help, exit(1)
- Initialization failure → exit(1)
- KeyboardInterrupt → graceful shutdown
- Other exceptions → print error, exit(1)

---

## Docker & Deployment

### Dockerfile

**Base Image**: `python:3.12-slim`

**Build Steps**:
1. Install build dependencies (gcc, libgmp-dev)
2. Set working directory `/app`
3. Copy `requirements.txt` → install dependencies
4. Copy source code
5. Set CMD to `python main.py`

**Optimization**: Dependencies cached in separate layer.

---

### docker-compose.yml

**Service**: `bot`

**Configuration**:
- Builds from local Dockerfile
- Loads `.env` file for credentials
- `stdin_open: true` + `tty: true` (interactive terminal)
- `restart: unless-stopped` (auto-restart on crash)

**Usage**:
```bash
docker compose up              # Start and watch logs
docker compose up -d           # Start in background
docker compose logs -f         # View logs (when detached)
docker compose down            # Stop gracefully
docker compose up --build      # Rebuild after changes
```

---

## Data Flow

### Initialization Flow

```
main.py
  └─ TradingBot.initialize()
      ├─ Create StarkPerpetualAccount (API credentials)
      ├─ Create PerpetualTradingClient (network config)
      ├─ MarketDataService (fetch price)
      ├─ PositionManager (fetch position)
      ├─ OrderManager (setup)
      └─ RiskManager (load limits)
```

### Trading Loop Flow

```
TradingBot.run()
  ├─ Loop every (3600 / trades_per_hour) seconds:
  │   ├─ MarketDataService.update() → Get current price
  │   ├─ PositionManager.update() → Get current position
  │   ├─ RiskManager.check_position_risk() → Check stop-loss/take-profit
  │   ├─ OrderManager.cancel_old_orders() → Clean stale orders
  │   ├─ For each strategy:
  │   │   ├─ Strategy.evaluate() → Generate signal
  │   │   ├─ Strategy.calculate_size() → Determine size
  │   │   ├─ RiskManager.validate_order_size() → Check limits
  │   │   └─ OrderManager.place_order() → Place order
  │   └─ Log statistics
  │
  └─ On shutdown:
      ├─ OrderManager.cancel_all_orders()
      └─ TradingClient.close()
```

### Order Placement Flow

```
Strategy.evaluate()
  └─ Returns Signal (or None)
      └─ Strategy.calculate_size()
          └─ RiskManager.validate_order_size()
              └─ OrderManager.calculate_optimal_price()
                  └─ OrderManager.place_order()
                      └─ TradingClient.place_order() (API call)
```

### Position Risk Check Flow

```
MarketDataService.market_price
  └─ PositionManager.get_pnl_percentage()
      └─ RiskManager.check_position_risk()
          └─ If STOP_LOSS or TAKE_PROFIT:
              └─ TradingBot._close_position()
                  └─ OrderManager.place_order(reduce_only=True)
```

---

## Key Dependencies

### Core Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| `x10-python-trading-starknet` | >=0.0.17 | Extended DEX SDK |
| `python-dotenv` | >=1.0.0 | Environment variable loading |

### Development Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| `pytest` | >=7.0.0 | Testing framework |
| `pytest-asyncio` | >=0.21.0 | Async test support |

### Built-in Libraries Used

- `asyncio`: Async/await support
- `decimal`: Precise decimal arithmetic
- `dataclasses`: Configuration classes
- `enum`: Signal types, risk actions
- `logging`: Logging system
- `collections.deque`: Price history (trend following)

---

## Key Concepts

### 1. Maker Orders (Post-Only)

Orders placed with `post_only=True` are maker orders:
- **Fee**: 0% (no fees)
- **Requirement**: Order must add liquidity (not take)
- **Pricing**: Must be at or better than best bid/ask

Bot uses spreads to ensure maker orders:
- BUY: `market_price - spread` (below market)
- SELL: `market_price + spread` (above market)

---

### 2. Spread Configuration

**Purpose**: Distance from market price to ensure maker orders.

**Calculation**:
```python
spread = market_price × (spread_percentage / 100)
```

**Trade-offs**:
- **Tighter spread** (0.03-0.05%): More fills, slightly more risk
- **Wider spread** (0.1-0.5%): Fewer fills, safer

**Aggressive Orders**: Use `spread / 2` for faster fills (e.g., closing positions).

---

### 3. Position Management

**Long Position**:
- Opened with BUY order
- Profit when price increases
- Closed with SELL order (`reduce_only=True`)

**Short Position**:
- Opened with SELL order
- Profit when price decreases
- Closed with BUY order (`reduce_only=True`)

---

### 4. Risk Limits

**Stop-Loss**:
- Closes position automatically at loss threshold
- Prevents large losses
- Default: 2.0% loss

**Take-Profit**:
- Closes position automatically at profit target
- Locks in gains
- Default: 3.0% profit

**Position Size Limits**:
- Prevents over-exposure
- Validates each order before placement
- Reduces order size if needed

---

## Extension Points

### Adding a New Strategy

1. Create class inheriting from `TradingStrategy`
2. Implement `evaluate()` and `calculate_size()`
3. Add to `main.py` in `create_strategies()`
4. Enable via `ENABLE_<STRATEGY_NAME>` in `.env`

**Example**:
```python
from src.strategies.base import TradingStrategy, Signal, SignalType

class MyStrategy(TradingStrategy):
    async def evaluate(self, market_price, position_side, position_size):
        # Your logic here
        return Signal(SignalType.BUY, strength=0.8, reason="...")
    
    def calculate_size(self, signal, available_balance, max_size):
        return max_size * Decimal(str(signal.strength))
```

---

## Testing

**Location**: `tests/`

**Fixtures** (`conftest.py`):
- `mock_trading_client`: Mock API client
- `sample_config`: Test configuration
- `mock_position`: Mock position object
- `mock_order`: Mock order object

**Run Tests**:
```bash
pytest
```

---

## Logging

**Output Locations**:
1. **Console**: Real-time output (stdout)
2. **File**: `extended_bot.log` (complete history)

**Log Format**:
```
2025-01-01 10:30:00 - src.bot - INFO - Starting trading loop
2025-01-01 10:30:01 - src.trading.market_data - INFO - Market BTC-USD: $42000.50
2025-01-01 10:30:02 - src.strategies.volume_strategy - INFO - Volume generation trade
```

**Log Levels**:
- `DEBUG`: Detailed debugging info
- `INFO`: General information (default)
- `WARNING`: Warning messages
- `ERROR`: Error messages

---

## Security Considerations

1. **API Keys**: Never committed, stored in `.env` (gitignored)
2. **File Permissions**: `.env` should have restricted permissions
3. **Testnet First**: Always test on testnet before mainnet
4. **Balance Checks**: Bot warns if available balance < $100
5. **Risk Limits**: Stop-loss prevents catastrophic losses

See `SECURITY.md` for detailed guidelines.

---

## Troubleshooting

### Common Issues

**"Insufficient balance"**
- Deposit more USDC
- Check minimum balance requirements

**"Order rejected: INVALID_PRICE"**
- Reduce `SPREAD_PERCENTAGE`
- Price may be too far from market

**"Rate limit exceeded"**
- Reduce `TRADES_PER_HOUR`
- Wait for rate limit reset

**"Max position size reached"**
- Increase `MAX_POSITION_SIZE` in `.env`
- Or reduce trade sizes

---

## Summary

This codebase is a well-structured, modular trading bot with:

✅ **Separation of Concerns**: Clear modules for trading, risk, strategies  
✅ **Extensibility**: Easy to add new strategies  
✅ **Risk Management**: Built-in stop-loss, take-profit, position limits  
✅ **Configuration**: Environment-based config with validation  
✅ **Logging**: Comprehensive logging for debugging  
✅ **Docker Support**: Easy deployment with Docker Compose  
✅ **Async Architecture**: Efficient async/await patterns  

The bot is designed for both volume generation and directional trading, with robust risk controls and monitoring capabilities.

---

**Last Updated**: 2025-01-04  
**Version**: 1.0.0

