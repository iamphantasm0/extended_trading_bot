# 🤖 Extended Exchange Trading Bot

An automated trading bot for Extended (formerly x10) perpetual DEX that generates trading volume while attempting to minimize losses or generate profits through smart order placement and position management.

## ⚡ Quick Start (Docker - Recommended)

1. **Install Docker Desktop** from [docker.com](https://www.docker.com/products/docker-desktop/)

2. **Configure your credentials:**
   ```bash
   cp .env.template .env
   # Edit .env with your API keys
   ```

3. **Run the bot:**
   ```bash
   docker compose up
   ```

4. **Stop the bot:** Press `Ctrl+C`

### Docker Commands Reference

| Command | What it does |
|---------|--------------|
| `docker compose up` | Start bot (watch logs in terminal, Ctrl+C to stop) |
| `docker compose up -d` | Start bot in background (detached) |
| `docker compose logs -f` | Watch live logs (when running with `-d`) |
| `docker compose down` | Stop bot gracefully (sends SIGTERM) |
| `docker compose up --build` | Rebuild after code/requirements changes |
| `docker compose run --rm bot` | Interactive mode (`q` + Enter to quit works) |

### Which command should I use?

- **First time / watching:** `docker compose up` (logs visible, Ctrl+C to stop)
- **Background operation:** `docker compose up -d` then `docker compose logs -f`
- **Interactive mode:** `docker compose run --rm bot` (type `q` to quit)
- **After code changes:** `docker compose up --build`

> **Note:** First run builds the image (~2-3 min). After that, runs are instant (image is cached). The `--rm` flag removes the container after exit, not the image.

---

## 🐍 Alternative: Run with Python

If you prefer running without Docker:

1. **Install Python 3.12** from [python.org](https://www.python.org/downloads/)

2. **Windows only:** Install [Microsoft C++ Build Tools](https://visualstudio.microsoft.com/visual-cpp-build-tools/) (required for dependencies)

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure credentials:**
   ```bash
   cp .env.template .env
   # Edit .env with your API keys
   ```

5. **Run the bot:**
   ```bash
   python main.py
   ```

6. **Stop the bot:** Type `q` + Enter, or `Ctrl+C`

## 🔒 Security First

Your API keys are **extremely sensitive**. This bot uses `.env` files to keep them secure:

- ✅ Credentials stored in `.env` (never in code)
- ✅ `.env` is in `.gitignore` (never committed to Git)
- ✅ File permissions set automatically
- ✅ No secrets in source code

**Read [SECURITY.md](SECURITY.md) for complete security guidelines.**

## 📚 Documentation

- **[Architecture Guide](ARCHITECTURE.md)** - Detailed code breakdown, all settings, and customization
- **[Security Guide](SECURITY.md)** - API key security best practices
- **[API Documentation](https://api.docs.extended.exchange/)** - Extended API reference
- **[Python SDK](https://github.com/x10xchange/python_sdk)** - Official Python SDK repository

## 🎯 Features

### Volume Generation
- Automated placement of small trades throughout the day
- Configurable trade sizes and frequencies
- Uses maker orders (0% fee) to minimize costs
- Random buy/sell to stay market-neutral

### Risk Management
- Automatic stop-loss and take-profit
- Position size limits
- Leverage controls
- Regular position monitoring

### Smart Trading
- Spreads orders to get better prices
- Cancels stale unfilled orders
- Supports multiple trading strategies
- Extensible for custom strategies

## ⚙️ Configuration

All settings are in your `.env` file. Key parameters:

```env
# Market to trade
MARKET=BTC-USD

# Volume Settings
TRADES_PER_HOUR=20               # Trade frequency (higher = more volume)
MIN_TRADE_SIZE=0.001             # Minimum trade size
MAX_TRADE_SIZE=0.01              # Maximum trade size

# Risk Management
MAX_POSITION_SIZE=0.1            # Max position allowed
MAX_LEVERAGE=10                  # Maximum leverage
STOP_LOSS_PERCENTAGE=2.0         # Auto-exit at -2% loss
TAKE_PROFIT_PERCENTAGE=3.0       # Auto-exit at +3% profit

# Order Placement
SPREAD_PERCENTAGE=0.1            # Distance from market price (0.1%)

# Strategies
ENABLE_TREND_FOLLOWING=true      # Follow price momentum
ENABLE_MEAN_REVERSION=true       # Trade reversals
```

### Volume Targeting Examples

| Balance | Leverage | Suggested Settings | Expected Volume/Hour |
|---------|----------|-------------------|---------------------|
| $8 | 50x | `TRADES_PER_HOUR=120`, `MIN_TRADE_SIZE=1`, `MAX_TRADE_SIZE=2` | ~$2,000 |
| $25 | 50x | `TRADES_PER_HOUR=140`, `MIN_TRADE_SIZE=2`, `MAX_TRADE_SIZE=5` | ~$5,000 |
| $100 | 10x | `TRADES_PER_HOUR=140`, `MIN_TRADE_SIZE=3`, `MAX_TRADE_SIZE=8` | ~$10,000 |

**Note:** Actual volume depends on order fill rate. Tighter `SPREAD_PERCENTAGE` (e.g., 0.03-0.05) = more fills but slightly more risk.

See **[ARCHITECTURE.md](ARCHITECTURE.md)** for detailed code breakdown and all available settings.

## 📊 What It Does

1. **Places regular small trades** to generate volume
   - Uses limit orders with spreads
   - Random buy/sell selection
   - Targets specified volume per hour

2. **Makes directional trades** when opportunities arise
   - Customizable strategies
   - More aggressive pricing for fills
   - Aims to capture profits

3. **Manages positions automatically**
   - Monitors P&L continuously
   - Exits at stop-loss or take-profit
   - Prevents over-exposure

4. **Maintains order book**
   - Cancels old unfilled orders
   - Prevents order accumulation
   - Keeps trading active

## ⚠️ Important Warnings

- **Start with testnet** - Always test thoroughly before using real money
- **This is not financial advice** - Educational purposes only
- **Trading involves risk** - You can lose money
- **Monitor regularly** - Don't leave unattended for long periods
- **Start small** - Use minimum sizes until comfortable

## 🛠️ Project Structure

```
.
├── main.py                    # Entry point
├── Dockerfile                 # Docker build instructions
├── docker-compose.yml         # Docker Compose config
├── src/                       # Source code
│   ├── bot.py                 # Bot coordinator
│   ├── config.py              # Configuration
│   ├── trading/               # Order & position management
│   ├── risk/                  # Risk management
│   ├── strategies/            # Trading strategies
│   └── utils/                 # Utilities
├── tests/                     # Unit tests
├── .env                       # YOUR CREDENTIALS (never commit!)
├── .env.template              # Template for .env file
├── requirements.txt           # Python dependencies
├── ARCHITECTURE.md            # Detailed code breakdown
└── README.md                  # This file
```

## 🚀 Usage Examples

### Docker (Recommended)

```bash
docker compose up              # Start bot
docker compose up -d           # Start in background
docker compose logs -f         # View logs
docker compose down            # Stop bot
docker compose up --build      # Rebuild after changes
```

### Python

```bash
python main.py
```

### Testing on Testnet

Set in your `.env` file:

```
USE_TESTNET=true
```

### Running on Mainnet

Only after thorough testing! Set in `.env`:

```
USE_TESTNET=false
```

### Running Tests

```bash
pip install pytest pytest-asyncio
pytest
```

## 📈 Adding Your Own Strategies

The bot uses a pluggable strategy system. Create a new strategy by extending the base class:

```python
from src.strategies.base import TradingStrategy, Signal, SignalType

class MyStrategy(TradingStrategy):
    def __init__(self):
        super().__init__("MyCustomStrategy")

    async def evaluate(self, market_price, position_side, position_size):
        # Your logic here - return Signal or None
        return Signal(
            signal_type=SignalType.BUY,
            strength=0.7,
            reason="My custom signal"
        )

    def calculate_size(self, signal, available_balance, max_size):
        # Return order size based on signal strength
        return max_size * Decimal(str(signal.strength))
```

Then add it to `main.py` in the `create_strategies()` function.

Built-in strategies:
- **VolumeStrategy** - Random buy/sell for volume generation
- **TrendFollowingStrategy** - Follows price momentum (buys uptrends, sells downtrends)

## 🔧 Troubleshooting

### Common Issues

**"Insufficient balance"**
- Deposit more USDC to your account
- Check minimum balance requirements

**"Order rejected: INVALID_PRICE"**
- Reduce `SPREAD_PERCENTAGE`
- Price may be too far from market

**"Rate limit exceeded"**
- Reduce `TRADES_PER_HOUR`
- Wait for rate limit to reset

See the [Architecture Guide](ARCHITECTURE.md) for more details.

## 📝 Logging

The bot logs all activity to:
- **Console**: Real-time output
- **extended_bot.log**: Complete history

Example log output:
```
2025-01-01 10:30:00 - INFO - Market BTC-USD: $42000.50
2025-01-01 10:30:01 - INFO - Placing volume trade: BUY 0.005 BTC-USD @ $41980.50
2025-01-01 10:30:02 - INFO - ✓ Order placed: ID 1234567890
2025-01-01 10:30:03 - INFO - Total volume generated: $2350.75
```

## 🤝 Contributing

Improvements welcome! Areas to enhance:
- Additional trading strategies
- Better error handling
- Performance tracking
- UI/monitoring dashboard
- Multi-market support

## ⚖️ License

This software is provided "as is" without warranty of any kind. Use at your own risk.

## 🔗 Resources

- **Extended Exchange**: https://app.extended.exchange/
- **Documentation**: https://docs.extended.exchange/
- **API Docs**: https://api.docs.extended.exchange/
- **Python SDK**: https://github.com/x10xchange/python_sdk
- **Discord**: https://discord.gg/extendedapp

## 💡 Tips

1. **Always start on testnet** - It's free and risk-free
2. **Use conservative settings** initially
3. **Monitor the logs** closely during first 24 hours
4. **Understand the fees** - 0% maker, 0.025% taker
5. **Set realistic targets** - Start small and scale up
6. **Never risk more than you can afford to lose**

## 📞 Support

Need help? Check these resources:

1. **[Architecture Guide](ARCHITECTURE.md)** - Detailed documentation
2. **Extended Discord** - Community support
3. **Log files** - Check `extended_bot.log` for errors
4. **GitHub Issues** - Report bugs or request features

## ✅ Checklist Before Running

- [ ] Python 3.10+ installed
- [ ] Dependencies installed (`pip install -r requirements.txt`)
- [ ] API credentials configured
- [ ] Tested with `quickstart.py`
- [ ] Read the [Architecture Guide](ARCHITECTURE.md)
- [ ] Started on testnet
- [ ] Configured risk parameters
- [ ] Understand the fees and risks

---

**Happy Trading! 🚀**

*Remember: This is an educational tool. Always do your own research and never invest more than you can afford to lose.*
