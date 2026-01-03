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

4. **Test your connection:**
   ```bash
   python quickstart.py
   ```

5. **Run the bot:**
   ```bash
   python extended_trading_bot.py
   ```

## 🔒 Security First

Your API keys are **extremely sensitive**. This bot uses `.env` files to keep them secure:

- ✅ Credentials stored in `.env` (never in code)
- ✅ `.env` is in `.gitignore` (never committed to Git)
- ✅ File permissions set automatically
- ✅ No secrets in source code

**Read [SECURITY.md](SECURITY.md) for complete security guidelines.**

## 📚 Documentation

- **[Complete Guide](GUIDE.md)** - Comprehensive guide covering everything from setup to advanced strategies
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

Key parameters you can adjust:

```python
# Volume Settings
VOLUME_TARGET_PER_HOUR = 10000  # USD volume target
MIN_TRADE_SIZE = 0.001           # Minimum trade size
MAX_TRADE_SIZE = 0.01            # Maximum trade size
TRADES_PER_HOUR = 20             # Trade frequency

# Risk Management
MAX_POSITION_SIZE = 0.1          # Max exposure
STOP_LOSS_PERCENTAGE = 2.0       # Auto-exit at -2%
TAKE_PROFIT_PERCENTAGE = 3.0     # Auto-exit at +3%
MAX_LEVERAGE = 10                # Maximum leverage

# Strategy
SPREAD_PERCENTAGE = 0.1          # Order spread (0.1%)
ENABLE_TREND_FOLLOWING = True    # Follow trends
ENABLE_MEAN_REVERSION = True     # Trade reversals
```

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

## 🛠️ File Structure

```
.
├── .env                       # YOUR CREDENTIALS (never commit!)
├── .env.template              # Template for .env file
├── .gitignore                 # Protects sensitive files
├── extended_trading_bot.py    # Main bot script
├── quickstart.py              # Setup and testing script
├── setup.py                   # Easy setup wizard
├── requirements.txt           # Python dependencies
├── config_template.py         # Configuration reference
├── GUIDE.md                   # Comprehensive user guide
├── SECURITY.md                # Security best practices
└── README.md                  # This file
```

## 🚀 Usage Examples

### Basic Usage
```bash
# 1. Test your setup
python quickstart.py

# 2. Run the bot
python extended_trading_bot.py
```

### Testing on Testnet
```python
# In extended_trading_bot.py, ensure:
USE_TESTNET = True
```

### Running on Mainnet
```python
# Only after thorough testing!
USE_TESTNET = False
```

## 📈 Adding Your Own Strategies

The bot is designed to be easily extended. Find this section in the code:

```python
# 5. Occasionally place directional trades
if random.random() < 0.3:  # 30% chance
    # ADD YOUR STRATEGY HERE
    side = random.choice([OrderSide.BUY, OrderSide.SELL])
    await self.place_directional_trade(side, "Your strategy reason")
```

Example strategies included in the guide:
- Momentum/trend following
- Mean reversion
- Time-based trading
- Technical indicator-based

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
