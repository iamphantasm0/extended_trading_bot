from x10.perpetual.configuration import TESTNET_CONFIG
print(f"Type: {type(TESTNET_CONFIG)}")
print(f"Value: {TESTNET_CONFIG}")
# Check if it has url attributes
if hasattr(TESTNET_CONFIG, 'api_url'):
    print(f"api_url: {TESTNET_CONFIG.api_url}")
elif hasattr(TESTNET_CONFIG, 'url'):
    print(f"url: {TESTNET_CONFIG.url}")
