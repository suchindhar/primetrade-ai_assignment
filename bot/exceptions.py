"""
Custom exceptions for the trading bot.
Provides granular error handling for different failure modes.
"""


class TradingBotError(Exception):
    """Base exception for all trading bot errors."""
    pass


class ValidationError(TradingBotError):
    """Raised when user input validation fails."""
    pass


class APIError(TradingBotError):
    """Raised when Binance API returns an error."""

    def __init__(self, message: str, status_code: int | None = None, response_body: dict | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.response_body = response_body or {}


class NetworkError(TradingBotError):
    """Raised when network connectivity issues occur."""
    pass


class OrderError(TradingBotError):
    """Raised when order placement fails."""
    pass


class AuthenticationError(TradingBotError):
    """Raised when API authentication fails."""
    pass
