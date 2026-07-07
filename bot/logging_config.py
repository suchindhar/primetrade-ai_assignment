"""
Structured logging configuration.
JSON-like structured logs for production observability,
with human-readable format for CLI output.
"""

import logging
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional

from rich.logging import RichHandler
from rich.console import Console


def setup_logging(
    log_dir: Path,
    log_level: int = logging.INFO,
    log_to_file: bool = True,
    console_output: bool = True,
) -> logging.Logger:
    """
    Configure structured logging for the trading bot.

    Args:
        log_dir: Directory to store log files
        log_level: Minimum logging level
        log_to_file: Whether to write logs to file
        console_output: Whether to output logs to console

    Returns:
        Configured logger instance
    """
    logger = logging.getLogger("trading_bot")
    logger.setLevel(log_level)
    logger.handlers = []  # Clear existing handlers

    # Formatters
    file_formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(funcName)s:%(lineno)d | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # File Handler - Detailed logs for audit trail
    if log_to_file:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = log_dir / f"trading_bot_{timestamp}.log"
        file_handler = logging.FileHandler(log_file, mode="a")
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)

        # Also create a persistent latest log
        latest_log = log_dir / "trading_bot.log"
        latest_handler = logging.FileHandler(latest_log, mode="a")
        latest_handler.setLevel(logging.DEBUG)
        latest_handler.setFormatter(file_formatter)
        logger.addHandler(latest_handler)

    # Console Handler - Rich formatted for UX
    if console_output:
        console = Console(stderr=True)
        rich_handler = RichHandler(
            console=console,
            rich_tracebacks=True,
            show_time=True,
            show_path=False,
        )
        rich_handler.setLevel(log_level)
        logger.addHandler(rich_handler)

    return logger


def get_logger(name: Optional[str] = None) -> logging.Logger:
    """Get configured logger instance."""
    return logging.getLogger(name or "trading_bot")
