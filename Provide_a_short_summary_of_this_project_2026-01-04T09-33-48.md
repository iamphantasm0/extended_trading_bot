[ ] NAME:Current Task List DESCRIPTION:Root task for conversation __NEW_AGENT__
-[x] NAME:Codebase Architecture Improvements DESCRIPTION:Refactor the trading bot codebase for better maintainability, testability, and extensibility
-[x] NAME:Remove debug/development artifacts DESCRIPTION:Remove inspect_*.py files, copy_sdk_files.py, and temp_sdk_view/ folder from repo. Add to .gitignore if needed.
-[x] NAME:Extract configuration to dataclass DESCRIPTION:Create src/config.py with TradingConfig dataclass. Replace global variables with typed config object loaded from .env
-[x] NAME:Create modular project structure DESCRIPTION:Create src/ directory structure with trading/, risk/, strategies/, utils/ submodules. Set up __init__.py files.
-[x] NAME:Extract order management logic DESCRIPTION:Move order placement, cancellation, and optimal price calculation to src/trading/order_manager.py
-[x] NAME:Extract position management logic DESCRIPTION:Move position tracking, P&L calculation, and position updates to src/trading/position_manager.py
-[x] NAME:Extract risk management logic DESCRIPTION:Move stop-loss, take-profit, position limits, and leverage controls to src/risk/risk_manager.py
-[x] NAME:Create abstract strategy interface DESCRIPTION:Create src/strategies/base.py with TradingStrategy ABC. Define should_trade() and calculate_size() abstract methods.
-[x] NAME:Implement volume generation strategy DESCRIPTION:Create src/strategies/volume_strategy.py implementing TradingStrategy for volume generation trades
-[x] NAME:Implement trend following strategy DESCRIPTION:Create src/strategies/trend_following.py with actual trend detection logic (replace random selection)
-[x] NAME:Refactor main bot as coordinator DESCRIPTION:Slim down ExtendedTradingBot to be a coordinator that uses injected dependencies (order_manager, position_manager, risk_manager, strategies)
-[x] NAME:Add testing infrastructure DESCRIPTION:Add pytest to requirements.txt, create tests/ directory, add basic unit tests for order_manager, position_manager, risk_manager
-[x] NAME:Add pyproject.toml for modern packaging DESCRIPTION:Create pyproject.toml with project metadata, dependencies, and build configuration. Optional: migrate from requirements.txt
-[x] NAME:Update README with new structure DESCRIPTION:Update README.md to reflect new modular structure, remove references to non-existent files
-[x] NAME:Implement asyncio.Event for instant quit response DESCRIPTION:Replace the polling-based quit check with an asyncio.Event that allows the bot to respond instantly when the user types 'q'
-[x] NAME:Add shutdown_event to TradingBot.__init__ DESCRIPTION:Create asyncio.Event() in the bot's constructor
-[x] NAME:Update _input_listener to set the event DESCRIPTION:When 'q' is received, call shutdown_event.set() in addition to setting is_running = False
-[x] NAME:Replace sleep loop with asyncio.wait_for DESCRIPTION:Replace the for loop with 2-second sleeps with asyncio.wait_for(shutdown_event.wait(), timeout=delay)
-[ ] NAME:Add multi-market trading support DESCRIPTION:Enable the bot to trade multiple markets simultaneously (e.g., BTC-USD, ETH-USD, HYPE-USD). This includes:
- Accept comma-separated MARKETS in .env (e.g., MARKETS=BTC-USD,ETH-USD,HYPE-USD)
- Create separate bot instances or concurrent tasks per market
- Independent position/risk management per market
- Aggregate logging and stats across all markets
- Optional: per-market configuration overrides (different sizes, strategies per market)
-[ ] NAME:Add maker/taker order config option DESCRIPTION:Add USE_POST_ONLY config option to .env to control order type:
- USE_POST_ONLY=true → Maker orders (lower fees, may reject if crosses spread)
- USE_POST_ONLY=false → Taker orders (guaranteed fill, higher fees)

Currently hardcoded to post_only=True for regular trades in src/bot.py line 246.

Low priority - current maker-only behavior is fine for most use cases.
-[ ] NAME:Count only filled orders towards volume DESCRIPTION:Currently the bot may count placed orders towards volume stats, but with post_only=True some orders may:
- Get rejected (if they would cross spread)
- Expire unfilled
- Partially fill

Update volume tracking to:
- Track order status after placement
- Only count actually filled quantity towards volume
- Show filled vs placed stats in logs
- More accurate volume reporting
-[ ] NAME:Adjust order size based on available balance DESCRIPTION:Dynamically adjust order sizes based on current available balance:

1. Fetch available balance before each trade
2. If balance < minimum threshold → skip order entirely
3. If balance is limited → reduce order size to fit available margin
4. Add config options:
   - MIN_BALANCE_THRESHOLD (skip trading if below this)
   - USE_BALANCE_PERCENTAGE (use X% of available balance per trade)

Prevents:
- Orders failing due to insufficient margin
- Over-leveraging when balance is low
- Wasted API calls for orders that will reject