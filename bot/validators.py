"""
Input validation layer.
Pydantic models for declarative validation,
with custom validators for Binance-specific rules.
"""

import re
from decimal import Decimal, ROUND_DOWN
from typing import Optional

from pydantic import BaseModel, Field, field_validator, model_validator

from .exceptions import ValidationError


class OrderRequest(BaseModel):
    """
    Validated order request model.
    All inputs are sanitized and validated before reaching the API layer.
    """

    symbol: str = Field(..., min_length=6, max_length=20)
    side: str = Field(..., pattern=r"^(BUY|SELL)$")
    order_type: str = Field(..., pattern=r"^(MARKET|LIMIT|STOP|STOP_MARKET)$")
    quantity: Decimal = Field(..., gt=0)
    price: Optional[Decimal] = Field(default=None, gt=0)
    stop_price: Optional[Decimal] = Field(default=None, gt=0)

    @field_validator("symbol")
    @classmethod
    def validate_symbol_format(cls, v: str) -> str:
        """Ensure symbol matches Binance Futures format (e.g., BTCUSDT)."""
        v = v.upper().strip()
        if not re.match(r"^[A-Z0-9]+USDT$", v):
            raise ValueError(f"Invalid symbol format: {v}. Expected format: XXXUSDT")
        return v

    @field_validator("side")
    @classmethod
    def validate_side_upper(cls, v: str) -> str:
        return v.upper().strip()

    @field_validator("order_type")
    @classmethod
    def validate_type_upper(cls, v: str) -> str:
        return v.upper().strip()

    @field_validator("quantity", "price", "stop_price", mode="before")
    @classmethod
    def parse_decimal(cls, v):
        """Parse string/float inputs to Decimal."""
        if v is None:
            return None
        return Decimal(str(v))

    @model_validator(mode="after")
    def validate_order_type_requirements(self):
        """Validate that required fields are present for each order type."""
        if self.order_type == "LIMIT":
            if self.price is None:
                raise ValueError("LIMIT orders require 'price'")
            if self.stop_price is not None:
                raise ValueError("LIMIT orders should not have 'stop_price'")

        elif self.order_type == "STOP":
            if self.price is None or self.stop_price is None:
                raise ValueError("STOP orders require both 'price' and 'stop_price'")

        elif self.order_type == "STOP_MARKET":
            if self.stop_price is None:
                raise ValueError("STOP_MARKET orders require 'stop_price'")
            if self.price is not None:
                raise ValueError("STOP_MARKET orders should not have 'price'")

        elif self.order_type == "MARKET":
            if self.price is not None:
                self.price = None
            if self.stop_price is not None:
                raise ValueError("MARKET orders should not have 'stop_price'")

        return self

    @model_validator(mode="after")
    def validate_quantity_precision(self):
        """Ensure quantity meets minimum requirements."""
        min_qty = Decimal("0.001")
        if self.quantity < min_qty:
            raise ValueError(f"Quantity must be at least {min_qty}")
        return self

    def to_binance_params(self) -> dict:
        """
        Convert to Binance API parameter format.
        Returns clean dict ready for API submission.
        """
        params = {
            "symbol": self.symbol,
            "side": self.side,
            "type": self.order_type,
            "quantity": str(self.quantize_quantity()),
        }

        if self.price is not None:
            params["price"] = str(self.quantize_price())

        if self.stop_price is not None:
            params["stopPrice"] = str(self.quantize_price(self.stop_price))

        if self.order_type == "LIMIT":
            params["timeInForce"] = "GTC"

        return params

    def quantize_quantity(self) -> Decimal:
        """Apply Binance quantity precision rules."""
        return self.quantity.quantize(Decimal("0.001"), rounding=ROUND_DOWN)

    def quantize_price(self, price: Optional[Decimal] = None) -> Decimal:
        """Apply Binance price precision rules."""
        p = price or self.price
        if p is None:
            return Decimal("0")
        return p.quantize(Decimal("0.01"), rounding=ROUND_DOWN)


def validate_symbol(symbol: str) -> str:
    """Quick symbol validation."""
    symbol = symbol.upper().strip()
    if not re.match(r"^[A-Z0-9]+USDT$", symbol):
        raise ValidationError(f"Invalid symbol: {symbol}")
    return symbol


def validate_side(side: str) -> str:
    """Validate order side."""
    side = side.upper().strip()
    if side not in ("BUY", "SELL"):
        raise ValidationError(f"Invalid side: {side}. Must be BUY or SELL")
    return side


def validate_order_type(order_type: str) -> str:
    """Validate order type."""
    order_type = order_type.upper().strip()
    if order_type not in ("MARKET", "LIMIT", "STOP", "STOP_MARKET"):
        raise ValidationError(f"Invalid order type: {order_type}")
    return order_type
