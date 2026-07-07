"""
Trading Bot package.
"""

from .client import BinanceFuturesClient
from .orders import OrderManager
from .validators import OrderRequest
from .logging_config import setup_logging, get_logger
from .exceptions import (
    TradingBotError,
    ValidationError,
    APIError,
    NetworkError,
    OrderError,
    AuthenticationError,
)

__all__ = [
    "BinanceFuturesClient",
    "OrderManager",
    "OrderRequest",
    "setup_logging",
    "get_logger",
    "TradingBotError",
    "ValidationError",
    "APIError",
    "NetworkError",
    "OrderError",
    "AuthenticationError",
]
