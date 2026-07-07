# Binance Futures Testnet Trading Bot

A production-ready Python application for placing orders on Binance Futures Testnet (USDT-M) with clean architecture, comprehensive logging, and robust error handling.

## Table of Contents
- [Setup](#setup)
- [Quick Start](#quick-start)
- [Usage Examples](#usage-examples)
- [Project Structure](#project-structure)
- [Architecture Decisions](#architecture-decisions)
- [Assumptions](#assumptions)

---

## Setup

### 1. Clone & Install

```bash
git clone <your-repo-url>
cd trading_bot
pip install -r requirements.txt
# OR with modern tooling:
pip install -e .
```

### 2. Binance Futures Testnet Setup

1. Visit https://demo.binance.com
2. Navigate to **Futures** tab → **API Management**
3. Generate API Key and Secret
4. **Important**: Fund your testnet account with test USDT (5000 USDT default)

### 3. Environment Configuration

```bash
export BINANCE_TESTNET_API_KEY="your_api_key_here"
export BINANCE_TESTNET_API_SECRET="your_secret_here"
```

Or create a `.env` file:
```env
BINANCE_TESTNET_API_KEY=your_api_key_here
BINANCE_TESTNET_API_SECRET=your_secret_here
```

---

## Quick Start

### Validate an order (no execution):
```bash
python cli.py validate BTCUSDT BUY MARKET 0.01
```

### Place a MARKET order:
```bash
python cli.py place BTCUSDT BUY MARKET 0.01
```

### Place a LIMIT order:
```bash
python cli.py place BTCUSDT BUY LIMIT 0.01 --price 65000.50
```

### Place a STOP order (stop-limit):
```bash
python cli.py place BTCUSDT SELL STOP 0.01 --price 60000 --stop-price 61000
```

### Place a STOP_MARKET order (stop-market):
```bash
python cli.py place BTCUSDT SELL STOP_MARKET 0.01 --stop-price 61000
```

### Check account balance:
```bash
python cli.py account
```

> **Note**: The bot supports `STOP` and `STOP_MARKET` order types for stop orders on Binance Futures Testnet. `STOP` requires both `--price` and `--stop-price`, while `STOP_MARKET` only requires `--stop-price`.

---

## Project Structure

| File | Purpose |
|------|---------|
| `bot/client.py` | Binance API wrapper with retry logic |
| `bot/orders.py` | Order business logic & formatting |
| `bot/validators.py` | Pydantic input validation |
| `bot/exceptions.py` | Custom exception hierarchy |
| `bot/logging_config.py` | Structured logging setup |
| `cli.py` | Typer CLI entry point |
| `config.py` | Centralized configuration |

---

## Architecture Decisions

| Decision | Rationale |
|----------|-----------|
| **Pydantic Validators** | Declarative, type-safe input validation with clear error messages |
| **Custom Exceptions** | Granular error handling distinguishes user errors from system failures |
| **Retry with Backoff** | Handles transient network failures gracefully |
| **Rich Console Output** | Professional UX for CLI tool |
| **Structured Logging** | File logs for audit trail, console logs for UX |

---

## Assumptions

1. **Testnet Only**: This bot is configured for Binance Futures Testnet (`https://demo-fapi.binance.com/fapi`)
2. **USDT-M Futures**: Only USD-Margined futures are supported (not COIN-M)
3. **Quantity Precision**: Simplified to 3 decimal places (production should fetch from `/fapi/v1/exchangeInfo`)
4. **Price Precision**: Simplified to 2 decimal places for BTCUSDT
5. **Python 3.10+**: Uses modern type hints

---

## Log Files

Logs are written to `logs/` directory:
- `trading_bot.log` - Rolling latest log
- `trading_bot_YYYYMMDD_HHMMSS.log` - Timestamped session logs

Example log output (successful orders):
```
2026-07-07 19:50:05 | INFO     | trading_bot | place_order:129 | Placing MARKET BUY order: 0.001 BTCUSDT
2026-07-07 19:50:05 | INFO     | trading_bot | _execute_with_retry:83 | API call successful: futures_create_order
2026-07-07 19:50:05 | INFO     | trading_bot | place_order:146 | Order placed successfully: {'orderId': 19854158458, 'status': 'NEW', ...}

2026-07-07 19:50:16 | INFO     | trading_bot | place_order:129 | Placing LIMIT SELL order: 0.001 BTCUSDT
2026-07-07 19:50:16 | INFO     | trading_bot | _execute_with_retry:83 | API call successful: futures_create_order
2026-07-07 19:50:16 | INFO     | trading_bot | place_order:146 | Order placed successfully: {'orderId': 19854200045, 'status': 'NEW', ...}
```

---

## Testing

Run validation without placing orders:
```bash
python cli.py validate BTCUSDT BUY MARKET 0.01
```

Test connectivity:
```python
from bot import BinanceFuturesClient
client = BinanceFuturesClient("key", "secret", testnet=True)
print(client.test_connectivity())  # Should print: True
```

---

## License

MIT License - For educational and evaluation purposes.
