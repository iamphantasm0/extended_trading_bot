import shutil
import os

# Source base
src_base = r"c:\Users\zero\Downloads\Telegram Desktop\Extended ammended\.venv\Lib\site-packages\x10\perpetual"
dst_base = r"c:\Users\zero\Downloads\Telegram Desktop\Extended ammended\temp_sdk_view"

os.makedirs(dst_base, exist_ok=True)

files_to_copy = [
    "orders.py",
    "trading_client/base_module.py",
    "trading_client/markets_information_module.py",
    "trading_client/account_module.py",
    "trading_client/trading_client.py"
]

for f in files_to_copy:
    src = os.path.join(src_base, f)
    dst = os.path.join(dst_base, f.replace("/", "_").replace("\\", "_"))
    try:
        shutil.copy(src, dst)
        print(f"Copied {src} to {dst}")
    except Exception as e:
        print(f"Failed to copy {src}: {e}")
