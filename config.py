"""
Configuration management for Trading Bot.
Centralizes all env vars and constants.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env file if present
load_dotenv()

# Base paths
BASE_DIR = Path(__file__).parent.absolute()
LOGS_DIR = BASE_DIR / "logs"
LOGS_DIR.mkdir(exist_ok=True)

# Binance Futures Testnet Configuration
TESTNET_BASE_URL = "https://testnet.binancefuture.com"

# API Credentials (NEVER hardcode in production - use env vars)
BINANCE_API_KEY = os.getenv("BINANCE_TESTNET_API_KEY", "")
BINANCE_API_SECRET = os.getenv("BINANCE_TESTNET_API_SECRET", "")

# Trading Constants
VALID_SYMBOLS = {"BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "ADAUSDT"}
VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_LIMIT"}

# Order defaults
DEFAULT_RECV_WINDOW = 5000  # ms
TIME_IN_FORCE_GTC = "GTC"  # Good Till Cancel

# Validation limits
MIN_QUANTITY = 0.001
MAX_QUANTITY = 1000.0
MIN_PRICE = 0.01
MAX_PRICE = 10_000_000.0


def validate_config() -> None:
    """Validate that required configuration is present."""
    if not BINANCE_API_KEY or not BINANCE_API_SECRET:
        raise ValueError(
            "Missing API credentials. Set BINANCE_TESTNET_API_KEY and "
            "BINANCE_TESTNET_API_SECRET environment variables."
        )
