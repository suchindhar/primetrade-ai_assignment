#!/usr/bin/env python3
"""
CLI entry point for Binance Futures Testnet Trading Bot.
Uses Typer for modern CLI UX with Rich for beautiful output.
"""

import os
import sys
import logging
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from bot import (
    BinanceFuturesClient,
    OrderManager,
    setup_logging,
    get_logger,
    ValidationError,
    APIError,
    NetworkError,
    OrderError,
)
from config import LOGS_DIR, BINANCE_API_KEY, BINANCE_API_SECRET

try:
    from pydantic import ValidationError as PydanticError
except ImportError:
    PydanticError = None


def format_validation_error(e: Exception) -> str:
    """Parse Pydantic errors into clean, user-friendly messages."""
    from pydantic import ValidationError as PydanticError

    if isinstance(e, PydanticError):
        errors = e.errors()
        lines = []
        for err in errors:
            loc = err.get("loc", [])
            field = loc[-1] if loc else "input"
            msg = err.get("msg", "Invalid value")
            input_val = err.get("input")

            # Clean up model-level validator messages
            if field == "input" and isinstance(msg, str):
                msg = msg.replace("Value error, ", "")

            # Only show input for field-level errors
            if field != "input" and input_val is not None and not isinstance(input_val, dict):
                lines.append(f"  {field}: {msg} (got: {input_val!r})")
            else:
                lines.append(f"  {field}: {msg}")
        return "\n".join(lines)
    return str(e)

# Initialize CLI
app = typer.Typer(
    name="trade",
    help="Binance Futures Testnet Trading Bot",
    rich_markup_mode="rich",
)
console = Console()

# Setup logging on module load
logger = setup_logging(LOGS_DIR, log_level=logging.INFO)


def get_credentials() -> tuple[str, str]:
    """Retrieve API credentials from environment or prompt."""
    key = BINANCE_API_KEY or os.getenv("BINANCE_TESTNET_API_KEY", "")
    secret = BINANCE_API_SECRET or os.getenv("BINANCE_TESTNET_API_SECRET", "")

    if not key or not secret:
        console.print("[yellow]API credentials not found in environment variables.[/]")
        console.print("[cyan]Please set BINANCE_TESTNET_API_KEY and BINANCE_TESTNET_API_SECRET[/]")
        raise typer.Exit(1)

    return key, secret


@app.command()
def place(
    symbol: str = typer.Argument(..., help="Trading pair (e.g., BTCUSDT)"),
    side: str = typer.Argument(..., help="Order side: BUY or SELL"),
    order_type: str = typer.Argument(..., help="Order type: MARKET, LIMIT, STOP, STOP_MARKET"),
    quantity: float = typer.Argument(..., help="Order quantity"),
    price: Optional[float] = typer.Option(
        None, "--price", "-p", help="Limit price (required for LIMIT / STOP)"
    ),
    stop_price: Optional[float] = typer.Option(
        None, "--stop-price", "-s", help="Stop trigger price (required for STOP / STOP_MARKET)"
    ),
    dry_run: bool = typer.Option(False, "--dry-run", help="Validate only, don't place order"),
):
    """
    Place an order on Binance Futures Testnet.

    Examples:

        python cli.py place BTCUSDT BUY MARKET 0.01

        python cli.py place BTCUSDT BUY LIMIT 0.01 --price 65000

        python cli.py place BTCUSDT SELL STOP 0.01 --price 60000 --stop-price 61000

        python cli.py place BTCUSDT SELL STOP_MARKET 0.01 --stop-price 61000
    """
    console.print(
        Panel.fit(
            f"[bold blue]Binance Futures Testnet Trading Bot[/]\n"
            f"Placing {side} {order_type} order for {quantity} {symbol}",
            border_style="blue",
        )
    )

    # Get credentials
    try:
        api_key, api_secret = get_credentials()
    except typer.Exit:
        return

    # Initialize client
    try:
        console.print("[cyan]Connecting to Testnet...[/]")
        client = BinanceFuturesClient(api_key, api_secret, testnet=True)

        # Test connectivity
        if not client.test_connectivity():
            console.print("[red]Failed to connect to Binance Futures Testnet[/]")
            raise typer.Exit(1)

        console.print("[green]Connection established[/]")
    except Exception as e:
        console.print(f"[red]Connection failed: {e}[/]")
        logger.exception("Connection failed")
        raise typer.Exit(1)

    # Place order
    try:
        manager = OrderManager(client)

        if dry_run:
            console.print("[yellow]DRY RUN MODE - Validating only[/]")
            from bot.validators import OrderRequest

            OrderRequest(
                symbol=symbol,
                side=side,
                order_type=order_type,
                quantity=quantity,
                price=price,
                stop_price=stop_price,
            )
            console.print("[green]Order parameters are valid[/]")
            return

        response = manager.place_order(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
        )

        # Final success message
        console.print(
            Panel(
                f"[bold green]Order placed successfully![/]\n"
                f"Order ID: [cyan]{response.get('orderId')}[/]\n"
                f"Status: [cyan]{response.get('status')}[/]",
                border_style="green",
            )
        )

    except PydanticError as e:
        console.print("[bold red]Validation Error:[/]")
        console.print(format_validation_error(e))
        logger.error(f"Validation error: {e}")
        raise typer.Exit(2)
    except ValidationError as e:
        console.print("[bold red]Validation Error:[/]")
        console.print(f"  {e}")
        logger.error(f"Validation error: {e}")
        raise typer.Exit(2)
    except APIError as e:
        console.print(f"[bold red]API Error:[/] {e}")
        if e.status_code:
            console.print(f"  Status Code: {e.status_code}")
        logger.error(f"API error: {e}")
        raise typer.Exit(3)
    except NetworkError as e:
        console.print(f"[bold red]Network Error:[/] {e}")
        logger.error(f"Network error: {e}")
        raise typer.Exit(4)
    except OrderError as e:
        console.print(f"[bold red]Order Error:[/] {e}")
        logger.error(f"Order error: {e}")
        raise typer.Exit(5)
    except Exception as e:
        console.print(f"[bold red]Unexpected Error:[/] {e}")
        logger.exception("Unexpected error")
        raise typer.Exit(6)


@app.command()
def account():
    """Display account information."""
    api_key, api_secret = get_credentials()

    try:
        client = BinanceFuturesClient(api_key, api_secret, testnet=True)
        info = client.get_account_info()

        from rich.table import Table

        table = Table(title="Account Information")
        table.add_column("Field", style="cyan")
        table.add_column("Value", style="green")

        table.add_row("Total Wallet Balance", info.get("totalWalletBalance", "N/A"))
        table.add_row("Total Unrealized PnL", info.get("totalUnrealizedProfit", "N/A"))
        table.add_row("Available Balance", info.get("availableBalance", "N/A"))

        console.print(table)

    except Exception as e:
        console.print(f"[red]Error: {e}[/]")


@app.command()
def validate(
    symbol: str = typer.Argument(...),
    side: str = typer.Argument(...),
    order_type: str = typer.Argument(...),
    quantity: float = typer.Argument(...),
    price: Optional[float] = typer.Option(None, "--price", "-p"),
    stop_price: Optional[float] = typer.Option(None, "--stop-price", "-s"),
):
    """Validate order parameters without placing an order."""
    try:
        from bot.validators import OrderRequest

        order = OrderRequest(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
        )
        console.print("[green]Valid input:[/]")
        console.print(order.model_dump_json(indent=2))
    except PydanticError as e:
        console.print("[red]Validation Error:[/]")
        console.print(format_validation_error(e))
    except Exception as e:
        console.print(f"[red]Invalid: {e}[/]")


@app.callback()
def main(
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable verbose logging"),
    log_file: Optional[Path] = typer.Option(None, "--log-file", help="Custom log file path"),
):
    """Binance Futures Testnet Trading Bot - CLI Tool"""
    if verbose:
        logging.getLogger("trading_bot").setLevel(logging.DEBUG)
    if log_file:
        handler = logging.FileHandler(log_file)
        handler.setFormatter(
            logging.Formatter("%(asctime)s | %(levelname)-8s | %(message)s")
        )
        logging.getLogger("trading_bot").addHandler(handler)


if __name__ == "__main__":
    app()
