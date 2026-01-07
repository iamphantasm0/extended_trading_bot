import asyncio
import inspect
from x10.perpetual.trading_client.trading_client import PerpetualTradingClient
from x10.perpetual.accounts import StarkPerpetualAccount
from x10.perpetual.configuration import TESTNET_CONFIG

async def main():
    print("Inspecting PerpetualTradingClient...")
    
    # Print signature parameters details
    sig = inspect.signature(PerpetualTradingClient.__init__)
    for name, param in sig.parameters.items():
        print(f"Param: {name}, Kind: {param.kind}")

    # Mock account
    account = StarkPerpetualAccount(
        vault=123,
        private_key="0x1",
        public_key="0x2",
        api_key="key"
    )
    
    print("\nTrying POSITIONAL arguments:")
    try:
        client = PerpetualTradingClient(TESTNET_CONFIG, account)
        print("✓ Client instantiated successfully with POSITIONAL args")
        print(f"Checking 'markets_info': {hasattr(client, 'markets_info')}")
    except Exception as e:
        print(f"Positional args failed: {e}")
        
if __name__ == "__main__":
    asyncio.run(main())
