import asyncio
import inspect
from x10.perpetual.trading_client.trading_client import PerpetualTradingClient
from x10.perpetual.accounts import StarkPerpetualAccount
from x10.perpetual.configuration import TESTNET_CONFIG

async def main():
    print("Inspecting SDK Runtime APIs...")
    
    # Mock account
    account = StarkPerpetualAccount(
        vault=123,
        private_key="1",
        public_key="2",
        api_key="key"
    )
    
    client = PerpetualTradingClient(TESTNET_CONFIG, account)
    
    # 1. Inspect get_markets
    print("\n--- get_markets ---")
    if hasattr(client, 'markets_info'):
        sig = inspect.signature(client.markets_info.get_markets)
        print(f"Signature: {sig}")
        print(f"Doc: {client.markets_info.get_markets.__doc__}")
    
    # 2. Inspect get_positions return hint
    print("\n--- get_positions ---")
    if hasattr(client, 'account'):
        sig = inspect.signature(client.account.get_positions)
        print(f"Signature: {sig}")
        
    # 3. Inspect get_open_orders return hint
    print("\n--- get_open_orders ---")
    if hasattr(client, 'account'):
        sig = inspect.signature(client.account.get_open_orders)
        print(f"Signature: {sig}")

if __name__ == "__main__":
    asyncio.run(main())
