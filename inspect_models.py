import inspect
try:
    from x10.perpetual.trading_client.base_module import WrappedApiResponse
    print("WrappedApiResponse found.")
    # Mock it to see what happens
    print(f"WrappedApiResponse attrs: {[a for a in dir(WrappedApiResponse) if not a.startswith('__')]}")
except ImportError as e:
    print(f"Failed to import WrappedApiResponse: {e}")

try:
    from x10.perpetual.orders import OpenOrderModel, OrderModel
    print("OpenOrderModel found.")
    # Check if it's a dataclass or NamedTuple
    print(f"OpenOrderModel attrs: {[a for a in dir(OpenOrderModel) if not a.startswith('__')]}")
    # Initialize one if possible
    try:
        print(f"OpenOrderModel signature: {inspect.signature(OpenOrderModel)}")
    except:
        pass
except ImportError as e:
    print(f"Failed to import OpenOrderModel: {e}")
