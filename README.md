# 🤖 Extended Exchange Trading Bot

An automated trading bot for Extended (formerly x10) perpetual DEX that generates trading volume while attempting to minimize losses or generate profits through smart order placement and position management.

## ⚡ Quick Start

1. **Install Python 3.10+** from [python.org](https://www.python.org/downloads/)

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the setup script (recommended):**
   ```bash
   python setup.py
   ```
   This will create your `.env` file and configure everything securely.

   **OR manually:**
   ```bash
   # Copy template to .env
   cp .env.template .env

   # Edit .env and add your credentials
   nano .env  # or use any text editor
   ```

4. **Run the bot:**
   ```bash
   # New modular version (recommended)
   python main.py

   # Or legacy version
   python extended_trading_bot.py
   ```

5. **Stop the bot gracefully:**
   - Type `q` + Enter, or
   - Press Ctrl+C

## 🔒 Security First

Your API keys are **extremely sensitive**. This bot uses `.env` files to keep them secure:

- ✅ Credentials stored in `.env` (never in code)
- ✅ `.env` is in `.gitignore` (never committed to Git)
- ✅ File permissions set automatically
- ✅ No secrets in source code

**Read [SECURITY.md](SECURITY.md) for complete security guidelines.**

## 📚 Documentation

- **[Architecture Guide](ARCHITECTURE.md)** - Detailed code breakdown, all settings, and customization
- **[Complete Guide](GUIDE.md)** - Setup to advanced strategies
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
├── main.py                    # New entry point (recommended)
├── extended_trading_bot.py    # Legacy monolithic bot
├── src/                       # Modular source code
│   ├── __init__.py
│   ├── bot.py                 # Bot coordinator
│   ├── config.py              # Configuration dataclasses
│   ├── trading/               # Order & position management
│   │   ├── order_manager.py
│   │   ├── position_manager.py
│   │   └── market_data.py
│   ├── risk/                  # Risk management
│   │   └── risk_manager.py
│   ├── strategies/            # Trading strategies
│   │   ├── base.py            # Strategy interface
│   │   ├── volume_strategy.py
│   │   └── trend_following.py
│   └── utils/                 # Utilities
│       ├── logging.py
│       └── exceptions.py
├── tests/                     # Unit tests
│   ├── test_config.py
│   ├── test_risk_manager.py
│   └── test_strategies.py
├── .env                       # YOUR CREDENTIALS (never commit!)
├── .env.template              # Template for .env file
├── requirements.txt           # Python dependencies
├── pyproject.toml             # Modern Python packaging
├── SECURITY.md                # Security best practices
└── README.md                  # This file
```

## 🚀 Usage Examples

### Basic Usage

```bash
# Run the modular bot (recommended)
python main.py

# Or run legacy version
python extended_trading_bot.py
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

See the [Complete Guide](GUIDE.md) for more troubleshooting tips.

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

1. **[Complete Guide](GUIDE.md)** - Detailed documentation
2. **Extended Discord** - Community support
3. **Log files** - Check `extended_bot.log` for errors
4. **GitHub Issues** - Report bugs or request features

## ✅ Checklist Before Running

- [ ] Python 3.10+ installed
- [ ] Dependencies installed (`pip install -r requirements.txt`)
- [ ] API credentials configured
- [ ] Tested with `quickstart.py`
- [ ] Read the [Complete Guide](GUIDE.md)
- [ ] Started on testnet
- [ ] Configured risk parameters
- [ ] Understand the fees and risks

---

**Happy Trading! 🚀**

*Remember: This is an educational tool. Always do your own research and never invest more than you can afford to lose.*
