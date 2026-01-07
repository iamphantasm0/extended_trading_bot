import asyncio
from x10.perpetual.trading_client.trading_client import PerpetualTradingClient
from x10.perpetual.accounts import StarkPerpetualAccount
from x10.perpetual.configuration import TESTNET_CONFIG

async def main():
    print("Inspecting PerpetualTradingClient instance...")
    
    # Mock account
    account = StarkPerpetualAccount(
        vault=123,
        private_key="0x1",
        public_key="0x2",
        api_key="key"
    )
    
    try:
        # CORRECTED ARGUMENT NAME: env
        client = PerpetualTradingClient(env=TESTNET_CONFIG, account=account)
        print("✓ Client instantiated successfully")
        
        # Check for specific modules used in the bot
        print(f"\nChecking 'markets_info': {hasattr(client, 'markets_info')}")
        if hasattr(client, 'markets_info'):
            print(" - markets_info exists")

        print(f"Checking 'account': {hasattr(client, 'account')}")
        print(f"Checking 'orders': {hasattr(client, 'orders')}")
        
    except Exception as e:
        print(f"Error during inspection: {e}")

if __name__ == "__main__":
    asyncio.run(main())
