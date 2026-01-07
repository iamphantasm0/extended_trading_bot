import inspect
from x10.perpetual.trading_client.markets_information_module import MarketsInformationModule
from x10.perpetual.trading_client.account_module import AccountModule

print("Inspecting SDK Classes Statically...")

# 1. Inspect get_markets
print("\n--- MarketsInformationModule.get_markets ---")
try:
    sig = inspect.signature(MarketsInformationModule.get_markets)
    print(f"Signature: {sig}")
except Exception as e:
    print(f"Error: {e}")

# 2. Inspect get_positions
print("\n--- AccountModule.get_positions ---")
try:
    sig = inspect.signature(AccountModule.get_positions)
    print(f"Signature: {sig}")
    # accessing type hints if available
    print(f"Type hints: {typing.get_type_hints(AccountModule.get_positions)}" if hasattr(inspect, 'get_type_hints') else "No type hints extraction here")
except Exception as e:
    print(f"Error: {e}")

# 3. Inspect get_open_orders
print("\n--- AccountModule.get_open_orders ---")
try:
    sig = inspect.signature(AccountModule.get_open_orders)
    print(f"Signature: {sig}")
except Exception as e:
    print(f"Error: {e}")
