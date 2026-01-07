# Extended Trading Bot - Architecture & Code Reference

> Technical breakdown of every file, notable lines, and how to customize the bot.

---

## 🐳 Running with Docker (Recommended)

### Quick Start

```bash
docker compose up    # Start bot and watch logs (Ctrl+C to stop)
```

### All Commands

| Command | What it does |
|---------|--------------|
| `docker compose up` | Start bot, watch logs in terminal (Ctrl+C to stop) |
| `docker compose up -d` | Start bot in background (detached mode) |
| `docker compose logs -f` | Watch live logs (when running with `-d`) |
| `docker compose down` | Stop bot gracefully (sends SIGTERM) |
| `docker compose up --build` | Rebuild image after code/requirements changes |
| `docker compose run --rm bot` | Interactive mode (stdin works, `q` to quit) |

### Understanding Docker Commands

**`docker compose up` vs `docker compose run`:**

| Aspect | `up` | `run --rm bot` |
|--------|------|----------------|
| Reuses container | Yes | No (creates new each time) |
| Interactive stdin | No | Yes (`q` works) |
| Auto-cleanup | No | Yes (with `--rm`) |
| Best for | Watching/production | Interactive/testing |

**What does `-d` mean?**
- Detached mode - runs in background, frees your terminal
- Use `docker compose logs -f` to see what it's doing
- Use `docker compose down` to stop it

**What does `--rm` mean?**
- Removes the container after exit (not the image)
- Image stays cached, so subsequent runs are instant
- Without `--rm`, stopped containers accumulate

**First run on new machine:**
- Builds image (~2-3 min, downloads dependencies)
- Image is cached for future runs

**Subsequent runs:**
- Instant (reuses cached image)
- Only rebuilds if `Dockerfile` or `requirements.txt` changes

### Stopping the Bot

Three ways to stop gracefully:

1. **Ctrl+C** - When running in foreground (`docker compose up`)
2. **`docker compose down`** - Sends SIGTERM, bot cleans up
3. **Type `q` + Enter** - Only works with `docker compose run --rm bot`

---

## 📁 Project Structure

```
extended_trading_bot/
├── main.py                 # Entry point - starts the bot
├── Dockerfile              # Docker build instructions
├── docker-compose.yml      # Docker Compose config
├── .env                    # Your settings (copy from .env.template)
├── .env.template           # Template with all available settings
├── src/
│   ├── bot.py              # Main coordinator - runs the trading loop
│   ├── config.py           # Loads settings from .env
│   ├── trading/
│   │   ├── order_manager.py    # Places & cancels orders
│   │   ├── position_manager.py # Tracks your open position
│   │   └── market_data.py      # Fetches current prices
│   ├── risk/
│   │   └── risk_manager.py     # Stop loss, take profit, position limits
│   ├── strategies/
│   │   ├── base.py             # Strategy interface
│   │   ├── volume_strategy.py  # Random buy/sell for volume
│   │   └── trend_following.py  # Follows price momentum
│   └── utils/
│       └── logging.py          # Console + file logging
└── tests/                  # Unit tests
```

---

## 🐳 Docker Files

### `Dockerfile`

| Line | Code | What it does |
|------|------|--------------|
| 2 | `FROM python:3.12-slim` | Base image - Python 3.12 on minimal Linux |
| 5-8 | `apt-get install gcc libgmp-dev` | Install C compiler for fastecdsa |
| 11 | `WORKDIR /app` | Set working directory inside container |
| 14-17 | `COPY requirements.txt` + `pip install` | Install dependencies (cached layer) |
| 20-21 | `COPY main.py` + `COPY src/` | Copy source code |
| 24 | `CMD ["python", "main.py"]` | Default command to run |

### `docker-compose.yml`

| Line | Code | What it does |
|------|------|--------------|
| 3 | `build: .` | Build using Dockerfile in current directory |
| 4-5 | `env_file: .env` | Load API keys from .env file |
| 6-7 | `stdin_open` + `tty` | Enable interactive terminal (type 'q' to quit) |
| 8 | `restart: unless-stopped` | Auto-restart if bot crashes |

---

## 🚀 Entry Point

### `main.py`

Starts the bot, loads config, creates strategies.

| Line | Code | What it does |
|------|------|--------------|
| 82 | `config = BotConfig.from_env()` | Loads all settings from `.env` |
| 104 | `strategies = create_strategies(config)` | Creates enabled strategies |
| 113 | `bot = TradingBot(config=config, strategies=strategies)` | Creates bot instance |
| 115 | `await bot.initialize()` | Connects to exchange |
| 120 | `await bot.run()` | Starts trading loop |

---

## ⚙️ Configuration

### `src/config.py`

All settings are defined here with defaults. Override via `.env` file.

#### Trading Settings (TradingConfig)

| Line | Variable | Default | Env Variable | Description |
|------|----------|---------|--------------|-------------|
| 29 | `market` | `"BTC-USD"` | `MARKET` | Trading pair |
| 30 | `min_trade_size` | `0.001` | `MIN_TRADE_SIZE` | Minimum order size |
| 31 | `max_trade_size` | `0.01` | `MAX_TRADE_SIZE` | Maximum order size |
| 32 | `trades_per_hour` | `20` | `TRADES_PER_HOUR` | Trade frequency |
| 33 | `volume_target_per_hour` | `10000` | `VOLUME_TARGET_PER_HOUR` | Target volume |
| 34 | `spread_percentage` | `0.1` | `SPREAD_PERCENTAGE` | Distance from market price |

#### Risk Settings (RiskConfig)

| Line | Variable | Default | Env Variable | Description |
|------|----------|---------|--------------|-------------|
| 40 | `max_position_size` | `0.1` | `MAX_POSITION_SIZE` | Maximum position allowed |
| 41 | `stop_loss_percentage` | `2.0` | `STOP_LOSS_PERCENTAGE` | Close at this % loss |
| 42 | `take_profit_percentage` | `3.0` | `TAKE_PROFIT_PERCENTAGE` | Close at this % profit |
| 43 | `max_leverage` | `10` | `MAX_LEVERAGE` | Maximum leverage |

---

## 🤖 Main Bot

### `src/bot.py`

The brain of the operation. Coordinates all components.

| Line | Code | What it does |
|------|------|--------------|
| 43 | `self.shutdown_event = asyncio.Event()` | Enables instant quit on 'q' |
| 70-74 | `StarkPerpetualAccount(...)` | Creates exchange account |
| 81 | `PerpetualTradingClient(...)` | Creates API client |
| 280 | `delay = 3600 / trades_per_hour` | Calculates wait between trades |
| 289 | `await self.market_data.update()` | Fetches current price |
| 292 | `await self._manage_position_risk()` | Checks stop loss / take profit |
| 295 | `await self.order_manager.cancel_old_orders()` | Cleans stale orders |
| 298-299 | `for strategy in self.strategies` | Executes each strategy |
| 308 | `await asyncio.wait_for(shutdown_event.wait(), timeout=delay)` | Waits or quits instantly |
| 330 | `await self.order_manager.cancel_all_orders()` | Cleanup on exit |
| 333 | `await self.trading_client.close()` | Closes API sessions |

---

## 📈 Trading Components

### `src/trading/order_manager.py`

Handles order placement and cancellation.

| Line | Code | What it does |
|------|------|--------------|
| 36 | `spread_percentage: float = 0.1` | Default spread from market |
| 69 | `spread = market_price * spread_percentage / 100` | Calculates spread |
| 74-77 | BUY: price - spread, SELL: price + spread | Sets order price |
| 109-117 | `await trading_client.place_order(...)` | Places order on exchange |
| 120-121 | `orders_placed += 1`, `total_volume += ...` | Tracks stats |
| 155-156 | Cancel orders older than `max_age_ms` | Removes stale orders |
| 181 | `await trading_client.orders.mass_cancel(...)` | Bulk cancel |

### `src/trading/position_manager.py`

Tracks your current position.

| Line | Code | What it does |
|------|------|--------------|
| 34-37 | LONG: `(current - entry) / entry * 100` | P&L for long positions |
| 36-37 | SHORT: `(entry - current) / entry * 100` | P&L for short positions |
| 64-66 | `has_position` property | Returns True if position exists |
| 90-101 | `await trading_client.account.get_positions(...)` | Fetches from exchange |

### `src/trading/market_data.py`

Fetches current market prices.

| Line | Code | What it does |
|------|------|--------------|
| 44-46 | `market_price` property | Returns last known price |
| 56-58 | `await trading_client.markets_info.get_markets(...)` | API call |
| 63 | `Decimal(market_data.market_stats.last_price)` | Extracts price |

---

## 🎯 Strategies

### `src/strategies/base.py`

Abstract base class all strategies inherit from.

| Line | Code | What it does |
|------|------|--------------|
| 18-21 | `SignalType.BUY / SELL` | Signal types |
| 35-38 | `Signal` dataclass | Contains type, strength, reason |
| 48-51 | `to_order_side()` | Converts signal to SDK OrderSide |
| 66-83 | `evaluate()` abstract method | Must return Signal or None |
| 86-103 | `calculate_size()` abstract method | Must return order size |

### `src/strategies/volume_strategy.py`

Generates volume by randomly buying/selling.

| Line | Code | What it does |
|------|------|--------------|
| 27-34 | `__init__(min_size, max_size)` | Configures size range |
| 51 | `random.choice([BUY, SELL])` | 50/50 random direction |
| 55 | `strength=0.5` | Medium strength (not aggressive) |
| 67-72 | Random size within min/max | Varies each trade |

### `src/strategies/trend_following.py`

Follows market momentum.

| Line | Code | What it does |
|------|------|--------------|
| 29 | `threshold_pct: float = 0.5` | Min momentum to trigger signal |
| 35 | `lookback_periods: int = 10` | Price history length |
| 41 | `deque(maxlen=lookback_periods)` | Rolling price window |
| 48-54 | `_calculate_momentum()` | % change from oldest to newest |
| 83-89 | `if momentum > threshold` → BUY | Uptrend detected |
| 91-97 | `if momentum < -threshold` → SELL | Downtrend detected |

---

## 📝 Logging

### `src/utils/logging.py`

Sets up console and file logging.

| Line | Code | What it does |
|------|------|--------------|
| 20 | `log_file = "extended_bot.log"` | Default log file |
| 39-41 | `StreamHandler(sys.stdout)` | Console output |
| 48-50 | `FileHandler(log_file)` | File output |
| 63-81 | `get_logger(name)` | Get logger for a module |

---

## 🔧 Configuration Examples

### More Trades (Higher Volume)

```env
# Trade every 30 seconds instead of every 3 minutes
TRADES_PER_HOUR=120
```

**Effect:** `delay = 3600 / 120 = 30 seconds` between trades

### Bigger Trade Sizes

```env
MIN_TRADE_SIZE=0.05
MAX_TRADE_SIZE=0.5
```

**Effect:** Each trade is 5x to 50x larger

### Higher Risk Profile

```env
# Allow larger losses before stopping
STOP_LOSS_PERCENTAGE=5.0

# Hold for bigger gains
TAKE_PROFIT_PERCENTAGE=10.0

# Allow 10x larger positions
MAX_POSITION_SIZE=1.0
```

### Lower Risk Profile

```env
# Tight stop loss
STOP_LOSS_PERCENTAGE=1.0

# Quick take profit
TAKE_PROFIT_PERCENTAGE=1.5

# Small positions only
MAX_POSITION_SIZE=0.05
```

### Aggressive Volume Generation

```env
TRADES_PER_HOUR=120
MIN_TRADE_SIZE=0.1
MAX_TRADE_SIZE=1.0
VOLUME_TARGET_PER_HOUR=500000
MAX_POSITION_SIZE=5.0
```

---

## 🔄 Trade Loop Flow

```
┌─────────────────────────────────────────────────────────────┐
│                        MAIN LOOP                            │
├─────────────────────────────────────────────────────────────┤
│  1. Update market price (market_data.update())              │
│  2. Check position risk (stop loss / take profit)           │
│  3. Cancel stale orders (> 15 min old)                      │
│  4. Execute each strategy:                                  │
│     - VolumeStrategy → random buy/sell                      │
│     - TrendFollowing → momentum-based signal                │
│  5. Log stats (orders placed, volume)                       │
│  6. Wait for delay OR quit signal                           │
│  7. Repeat until 'q' pressed                                │
└─────────────────────────────────────────────────────────────┘
```

---

## 📊 Key Formulas

### Trade Delay
```
delay_seconds = 3600 / TRADES_PER_HOUR
```

### Order Price
```
spread = market_price × (SPREAD_PERCENTAGE / 100)

BUY price  = market_price - spread
SELL price = market_price + spread
```

### P&L Calculation
```
LONG:  pnl% = ((current_price - entry_price) / entry_price) × 100
SHORT: pnl% = ((entry_price - current_price) / entry_price) × 100
```

### Momentum (Trend Following)
```
momentum% = ((newest_price - oldest_price) / oldest_price) × 100
```

---

## 🗂️ File Quick Reference

| File | Purpose | Key Lines |
|------|---------|-----------|
| `main.py` | Entry point | 82, 113, 120 |
| `src/config.py` | Settings | 30-34, 40-43 |
| `src/bot.py` | Main loop | 280, 308 |
| `src/trading/order_manager.py` | Orders | 109-117, 181 |
| `src/trading/position_manager.py` | Position | 90-101 |
| `src/trading/market_data.py` | Prices | 56-63 |
| `src/risk/risk_manager.py` | Risk | 64-70 |
| `src/strategies/volume_strategy.py` | Volume | 51 |
| `src/strategies/trend_following.py` | Trends | 83-97 |
