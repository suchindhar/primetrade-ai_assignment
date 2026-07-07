"""
Binance Futures Testnet API Client.
Wraps python-binance with retry logic, logging, and error handling.
"""

import time
import logging
from typing import Dict, Any

from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceOrderException
from requests.exceptions import RequestException, Timeout, ConnectionError as ReqConnectionError

from .exceptions import APIError, NetworkError, AuthenticationError, OrderError
from .validators import OrderRequest

logger = logging.getLogger("trading_bot")


class BinanceFuturesClient:
    """
    Production-grade Binance Futures Testnet client.

    Features:
    - Automatic retry with exponential backoff
    - Comprehensive request/response logging
    - Graceful error handling with custom exceptions
    """

    MAX_RETRIES = 3
    RETRY_DELAY_BASE = 1.0  # seconds

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        testnet: bool = True,
        recv_window: int = 5000,
    ):
        if not api_key or not api_secret:
            raise AuthenticationError("API key and secret are required")

        self.api_key = api_key
        self.api_secret = api_secret
        self.recv_window = recv_window

        try:
            self.client = Client(
                api_key=api_key,
                api_secret=api_secret,
                testnet=testnet,
            )
            # Force futures demo testnet URL
            if testnet:
                self.client.FUTURES_TESTNET_URL = "https://demo-fapi.binance.com/fapi"
                self.client.futures_url = "https://demo-fapi.binance.com/fapi"
            logger.info("Binance Futures Testnet client initialized")
        except Exception as e:
            logger.error(f"Failed to initialize client: {e}")
            raise AuthenticationError(f"Client initialization failed: {e}")

    def _execute_with_retry(self, func, *args, **kwargs) -> Dict[str, Any]:
        """
        Execute API call with exponential backoff retry.

        Args:
            func: API function to call
            *args, **kwargs: Arguments for the function

        Returns:
            API response as dictionary

        Raises:
            NetworkError: After max retries exhausted
            APIError: For API-specific errors
        """
        last_exception = None

        for attempt in range(1, self.MAX_RETRIES + 1):
            try:
                logger.debug(f"API call attempt {attempt}/{self.MAX_RETRIES}: {func.__name__}")
                response = func(*args, **kwargs)
                logger.info(f"API call successful: {func.__name__}")
                return response

            except BinanceAPIException as e:
                logger.error(
                    f"Binance API error: status={e.status_code}, code={e.code}, msg={e.message}"
                )
                raise APIError(
                    message=f"Binance API Error {e.code}: {e.message}",
                    status_code=e.status_code,
                    response_body={"code": e.code, "msg": e.message},
                )

            except BinanceOrderException as e:
                logger.error(f"Order error: status={e.status_code}, msg={e.message}")
                raise OrderError(f"Order failed: {e.message}")

            except (Timeout, ReqConnectionError) as e:
                last_exception = e
                wait_time = self.RETRY_DELAY_BASE * (2 ** (attempt - 1))
                logger.warning(
                    f"Network error on attempt {attempt}: {e}. "
                    f"Retrying in {wait_time}s..."
                )
                time.sleep(wait_time)

            except RequestException as e:
                last_exception = e
                logger.warning(f"Request error: {e}")
                if attempt < self.MAX_RETRIES:
                    time.sleep(self.RETRY_DELAY_BASE)

        raise NetworkError(
            f"Failed after {self.MAX_RETRIES} attempts. Last error: {last_exception}"
        )

    def place_order(self, order_request: OrderRequest) -> Dict[str, Any]:
        """
        Place a futures order on the testnet.

        Args:
            order_request: Validated order parameters

        Returns:
            Order response from Binance
        """
        logger.info(
            f"Placing {order_request.order_type} {order_request.side} order: "
            f"{order_request.quantity} {order_request.symbol}"
        )

        params = order_request.to_binance_params()
        params["recvWindow"] = self.recv_window

        logger.debug(f"Order parameters: {params}")

        try:
            response = self._execute_with_retry(
                self.client.futures_create_order,
                **params,
            )

            formatted_response = self._format_order_response(response)
            logger.info(f"Order placed successfully: {formatted_response}")

            return formatted_response

        except (APIError, OrderError):
            raise
        except Exception as e:
            logger.exception("Unexpected error placing order")
            raise OrderError(f"Unexpected error: {str(e)}")

    def get_account_info(self) -> Dict[str, Any]:
        """Fetch account information for validation."""
        try:
            return self._execute_with_retry(self.client.futures_account)
        except Exception as e:
            logger.error(f"Failed to fetch account info: {e}")
            raise APIError(f"Account info failed: {e}")

    def get_exchange_info(self) -> Dict[str, Any]:
        """Fetch exchange info for symbol validation."""
        try:
            return self._execute_with_retry(self.client.futures_exchange_info)
        except Exception as e:
            logger.error(f"Failed to fetch exchange info: {e}")
            raise APIError(f"Exchange info failed: {e}")

    def _format_order_response(self, response: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize order response for consistent output."""
        return {
            "orderId": response.get("orderId"),
            "symbol": response.get("symbol"),
            "status": response.get("status"),
            "side": response.get("side"),
            "type": response.get("type"),
            "executedQty": response.get("executedQty", "0"),
            "cumQuote": response.get("cumQuote", "0"),
            "avgPrice": response.get("avgPrice", "0"),
            "price": response.get("price", "0"),
            "origQty": response.get("origQty", "0"),
            "time": response.get("updateTime", response.get("time")),
        }

    def test_connectivity(self) -> bool:
        """Test API connectivity."""
        try:
            ping = self.client.futures_ping()
            logger.info(f"Ping successful: {ping}")
            return True
        except Exception as e:
            logger.error(f"Connectivity test failed: {e}")
            return False
