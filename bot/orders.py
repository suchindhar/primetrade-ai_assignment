"""
Order placement logic and response formatting.
Separates business logic from API transport layer.
"""

import logging
from typing import Dict, Any, Optional
from decimal import Decimal

from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from .client import BinanceFuturesClient
from .validators import OrderRequest
from .exceptions import OrderError, ValidationError

try:
    from pydantic import ValidationError as PydanticError
except ImportError:
    PydanticError = Exception

logger = logging.getLogger("trading_bot")
console = Console()


class OrderManager:
    """
    High-level order management with formatted output.
    Handles the complete order lifecycle: validation -> placement -> reporting.
    """

    def __init__(self, client: BinanceFuturesClient):
        self.client = client

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float | Decimal,
        price: Optional[float | Decimal] = None,
        stop_price: Optional[float | Decimal] = None,
    ) -> Dict[str, Any]:
        """
        Execute a complete order flow with validation and reporting.

        Args:
            symbol: Trading pair (e.g., BTCUSDT)
            side: BUY or SELL
            order_type: MARKET, LIMIT, or STOP_LIMIT
            quantity: Order quantity
            price: Limit price (required for LIMIT/STOP_LIMIT)
            stop_price: Trigger price (required for STOP_LIMIT)

        Returns:
            Formatted order response
        """
        # Step 1: Validate and build request
        try:
            order_request = OrderRequest(
                symbol=symbol,
                side=side,
                order_type=order_type,
                quantity=quantity,
                price=price,
                stop_price=stop_price,
            )
            logger.info(f"Order request validated: {order_request.model_dump()}")
        except PydanticError:
            raise
        except ValidationError:
            raise
        except Exception as e:
            raise ValidationError(f"Invalid input: {e}")

        # Step 2: Display order summary
        self._print_order_summary(order_request)

        # Step 3: Place order via API
        response = self.client.place_order(order_request)

        # Step 4: Display results
        self._print_order_response(response)

        return response

    def _print_order_summary(self, order: OrderRequest) -> None:
        """Print formatted order request summary."""
        table = Table(
            title="Order Request Summary",
            show_header=True,
            header_style="bold magenta",
        )
        table.add_column("Field", style="cyan")
        table.add_column("Value", style="green")

        table.add_row("Symbol", order.symbol)
        side_color = "green" if order.side == "BUY" else "red"
        table.add_row("Side", f"[bold {side_color}]{order.side}[/]")
        table.add_row("Type", order.order_type)
        table.add_row("Quantity", str(order.quantity))

        if order.price:
            table.add_row("Price", str(order.price))
        if order.stop_price:
            table.add_row("Stop Price", str(order.stop_price))

        console.print(Panel(table, border_style="blue"))
        logger.info(f"Order summary displayed for {order.symbol} {order.side}")

    def _print_order_response(self, response: Dict[str, Any]) -> None:
        """Print formatted order response."""
        status = response.get("status", "UNKNOWN")
        status_color = {
            "FILLED": "green",
            "PARTIALLY_FILLED": "yellow",
            "NEW": "blue",
            "CANCELED": "red",
            "REJECTED": "red",
        }.get(status, "white")

        table = Table(
            title=f"Order Response (Status: [{status_color}]{status}[/{status_color}])",
            show_header=True,
            header_style="bold magenta",
        )
        table.add_column("Field", style="cyan")
        table.add_column("Value", style="green")

        fields = [
            ("Order ID", str(response.get("orderId", "N/A"))),
            ("Symbol", response.get("symbol", "N/A")),
            ("Status", f"[bold {status_color}]{status}[/]"),
            ("Side", response.get("side", "N/A")),
            ("Type", response.get("type", "N/A")),
            ("Executed Qty", response.get("executedQty", "0")),
            ("Avg Price", response.get("avgPrice", "0")),
            ("Original Qty", response.get("origQty", "0")),
        ]

        for field, value in fields:
            table.add_row(field, value)

        border = "green" if status == "FILLED" else "yellow"
        console.print(Panel(table, border_style=border))

        logger.info(f"Order response: id={response.get('orderId')}, status={status}")
