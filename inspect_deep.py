import inspect
from x10.perpetual.trading_client.markets_information_module import MarketsInformationModule
from x10.perpetual.trading_client.account_module import AccountModule
# Try to import WrappedApiResponse to inspect it
try:
    from x10.perpetual.trading_client.base_module import WrappedApiResponse
    print("Imported WrappedApiResponse successfully")
except ImportError:
    print("Could not import WrappedApiResponse directly")

print("\n--- MarketsInformationModule.get_markets ---")
print(f"Sig: {inspect.signature(MarketsInformationModule.get_markets)}")

print("\n--- WrappedApiResponse Inspection ---")
try:
    # If we can't import it, we can't inspect it easily without an instance.
    # But usually it has a .data attribute.
    pass
except:
    pass

# Check if OpenOrderModel is available
try:
    from x10.perpetual.orders import OrderModel
    print("Imported OrderModel")
    print(f"OrderModel dir: {[x for x in dir(OrderModel) if not x.startswith('_')]}")
except ImportError:
    print("Could not import OrderModel")
