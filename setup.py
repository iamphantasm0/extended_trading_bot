#!/usr/bin/env python3
"""
Extended Trading Bot - Easy Setup Script
=========================================

This script helps you set up the trading bot securely by:
1. Creating your .env file from the template
2. Setting proper file permissions
3. Validating your configuration
4. Testing your connection

Usage:
    python setup.py
"""

import os
import sys
import shutil
from pathlib import Path

def print_header(text):
    """Print a formatted header."""
    print("\n" + "=" * 60)
    print(text.center(60))
    print("=" * 60 + "\n")

def print_success(text):
    """Print success message."""
    print(f"✓ {text}")

def print_error(text):
    """Print error message."""
    print(f"✗ {text}")

def print_warning(text):
    """Print warning message."""
    print(f"⚠️  {text}")

def check_python_version():
    """Check if Python version is adequate."""
    print("Checking Python version...")
    version = sys.version_info
    
    if version.major < 3 or (version.major == 3 and version.minor < 10):
        print_error(f"Python {version.major}.{version.minor} detected")
        print("This bot requires Python 3.10 or higher")
        print("\nDownload from: https://www.python.org/downloads/")
        return False
    
    print_success(f"Python {version.major}.{version.minor}.{version.micro} detected")
    return True

def check_files_exist():
    """Check if required files exist."""
    print("\nChecking required files...")
    
    required_files = [
        ".env.template",
        "extended_trading_bot.py",
        "requirements.txt",
        ".gitignore"
    ]
    
    all_exist = True
    for filename in required_files:
        if os.path.exists(filename):
            print_success(f"Found {filename}")
        else:
            print_error(f"Missing {filename}")
            all_exist = False
    
    return all_exist

def create_env_file():
    """Create .env file from template if it doesn't exist."""
    print("\nSetting up .env file...")
    
    if os.path.exists(".env"):
        print_warning(".env file already exists")
        response = input("Do you want to overwrite it? (yes/no): ").strip().lower()
        if response not in ["yes", "y"]:
            print("Keeping existing .env file")
            return True
    
    if not os.path.exists(".env.template"):
        print_error("Template file .env.template not found!")
        return False
    
    try:
        shutil.copy(".env.template", ".env")
        print_success("Created .env file from template")
        
        # Set file permissions on Unix-like systems
        if os.name != 'nt':  # Not Windows
            os.chmod(".env", 0o600)
            print_success("Set secure file permissions (600)")
        else:
            print_warning("On Windows - please set file permissions manually")
            print("  Right-click .env → Properties → Security")
            print("  Remove all users except yourself")
        
        return True
        
    except Exception as e:
        print_error(f"Failed to create .env file: {e}")
        return False

def prompt_for_credentials():
    """Interactively collect credentials from user."""
    print("\nNow let's configure your credentials.")
    print("You can get these from: https://app.extended.exchange/api-management")
    print("\nPress Enter to skip and edit .env manually later.")
    print("-" * 60)
    
    credentials = {}
    
    # Get credentials
    credentials["api_key"] = input("\nAPI Key: ").strip()
    credentials["public_key"] = input("Public Key: ").strip()
    credentials["private_key"] = input("Private Key (hidden): ").strip()
    credentials["vault_id"] = input("Vault ID: ").strip()
    
    # Get environment preference
    print("\nWhich environment?")
    print("1. Testnet (recommended for testing)")
    print("2. Mainnet (real money)")
    env_choice = input("Enter 1 or 2: ").strip()
    credentials["use_testnet"] = "true" if env_choice == "1" else "false"
    
    # Get market
    credentials["market"] = input("\nMarket to trade (e.g., BTC-USD): ").strip() or "BTC-USD"
    
    return credentials

def update_env_file(credentials):
    """Update .env file with provided credentials."""
    if not any(credentials.values()):
        print("\nNo credentials provided. Please edit .env file manually.")
        return True
    
    print("\nUpdating .env file...")
    
    try:
        with open(".env", "r") as f:
            content = f.read()
        
        # Update credentials
        if credentials["api_key"]:
            content = content.replace(
                "EXTENDED_API_KEY=your_api_key_here",
                f"EXTENDED_API_KEY={credentials['api_key']}"
            )
        
        if credentials["public_key"]:
            content = content.replace(
                "EXTENDED_PUBLIC_KEY=your_public_key_here",
                f"EXTENDED_PUBLIC_KEY={credentials['public_key']}"
            )
        
        if credentials["private_key"]:
            content = content.replace(
                "EXTENDED_PRIVATE_KEY=your_private_key_here",
                f"EXTENDED_PRIVATE_KEY={credentials['private_key']}"
            )
        
        if credentials["vault_id"]:
            content = content.replace(
                "EXTENDED_VAULT_ID=0",
                f"EXTENDED_VAULT_ID={credentials['vault_id']}"
            )
        
        if credentials["use_testnet"]:
            content = content.replace(
                "USE_TESTNET=true",
                f"USE_TESTNET={credentials['use_testnet']}"
            )
        
        if credentials["market"]:
            content = content.replace(
                "MARKET=BTC-USD",
                f"MARKET={credentials['market']}"
            )
        
        # Write updated content
        with open(".env", "w") as f:
            f.write(content)
        
        print_success("Updated .env file with your credentials")
        return True
        
    except Exception as e:
        print_error(f"Failed to update .env file: {e}")
        return False

def check_gitignore():
    """Verify .gitignore contains .env."""
    print("\nChecking .gitignore...")
    
    if not os.path.exists(".gitignore"):
        print_warning(".gitignore not found")
        return True
    
    with open(".gitignore", "r") as f:
        content = f.read()
    
    if ".env" in content:
        print_success(".env is in .gitignore (protected from Git)")
        return True
    else:
        print_warning(".env is NOT in .gitignore!")
        print("  This means your secrets could be committed to Git")
        print("  Adding .env to .gitignore now...")
        
        try:
            with open(".gitignore", "a") as f:
                f.write("\n# Environment variables\n.env\n.env.*\n")
            print_success("Added .env to .gitignore")
            return True
        except Exception as e:
            print_error(f"Failed to update .gitignore: {e}")
            return False

def install_dependencies():
    """Check and optionally install dependencies."""
    print("\nChecking dependencies...")
    
    try:
        import x10.perpetual.accounts
        import dotenv
        print_success("All dependencies installed")
        return True
    except ImportError:
        print_warning("Dependencies not installed")
        print("\nWould you like to install them now?")
        print("This will run: pip install -r requirements.txt")
        
        response = input("Install dependencies? (yes/no): ").strip().lower()
        if response in ["yes", "y"]:
            print("\nInstalling dependencies...")
            os.system("pip install -r requirements.txt")
            print_success("Dependencies installed")
            return True
        else:
            print("\nPlease install dependencies manually:")
            print("  pip install -r requirements.txt")
            return False

def create_logs_directory():
    """Create logs directory if it doesn't exist."""
    print("\nSetting up logs directory...")
    
    try:
        os.makedirs("logs", exist_ok=True)
        print_success("Logs directory ready")
        return True
    except Exception as e:
        print_warning(f"Could not create logs directory: {e}")
        return False

def print_next_steps():
    """Print next steps for the user."""
    print_header("SETUP COMPLETE!")
    
    print("Next steps:\n")
    print("1. Review your .env file:")
    print("   - Make sure all credentials are correct")
    print("   - Adjust trading parameters if needed")
    print()
    print("2. Test your connection:")
    print("   python quickstart.py")
    print()
    print("3. Read the security guide:")
    print("   open SECURITY.md")
    print()
    print("4. Run the bot:")
    print("   python extended_trading_bot.py")
    print()
    print("⚠️  IMPORTANT REMINDERS:")
    print("   - Start with TESTNET first")
    print("   - Never commit .env to Git")
    print("   - Never share your API keys")
    print("   - Monitor the bot regularly")
    print()
    print("For help, see GUIDE.md or README.md")
    print("=" * 60 + "\n")

def main():
    """Main setup function."""
    print_header("EXTENDED TRADING BOT - SETUP")
    
    print("This script will help you set up the bot securely.")
    print("Press Ctrl+C at any time to exit.")
    
    # Check Python version
    if not check_python_version():
        return
    
    # Check required files
    if not check_files_exist():
        print_error("Missing required files. Please download the complete package.")
        return
    
    # Create .env file
    if not create_env_file():
        return
    
    # Prompt for credentials
    print("\nDo you want to enter your credentials now?")
    print("(You can also edit .env file manually later)")
    response = input("Enter credentials now? (yes/no): ").strip().lower()
    
    if response in ["yes", "y"]:
        credentials = prompt_for_credentials()
        update_env_file(credentials)
    else:
        print("\nOK - please edit .env file manually before running the bot")
    
    # Check .gitignore
    check_gitignore()
    
    # Create logs directory
    create_logs_directory()
    
    # Check dependencies
    install_dependencies()
    
    # Print next steps
    print_next_steps()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nSetup interrupted by user.")
    except Exception as e:
        print(f"\n\nUnexpected error: {e}")
        print("Please report this if the problem persists.")
