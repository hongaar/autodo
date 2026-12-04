"""Prices, costs and budgets in integer micro-units of one currency (LLM-008, P10)."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation

MICRO = 1_000_000
TOKENS_PER_PRICE = 1_000_000
CURRENCY_SETTING = "llm.currency"
DEFAULT_CURRENCY = "USD"


def parse_money(text: str) -> int:
    """A non-negative amount as typed (``0.15``), in micro-units. Raises ``ValueError``."""
    try:
        value = Decimal(text.strip())
    except InvalidOperation:
        raise ValueError(f"not a number: {text!r}") from None
    if not value.is_finite() or value < 0:
        raise ValueError(f"not a non-negative number: {text!r}")
    micro = value * MICRO
    if micro != micro.to_integral_value():
        raise ValueError(f"more than six decimals: {text!r}")
    return int(micro)


def money_text(micro: int) -> str:
    """Micro-units as a plain decimal with at least two decimals (``0.000526``, ``1.00``)."""
    whole, frac = divmod(micro, MICRO)
    digits = f"{frac:06d}".rstrip("0")
    return f"{whole}.{digits.ljust(2, '0')}"


def call_cost(
    tokens_in: int, tokens_out: int, price_in_micro: int | None, price_out_micro: int | None
) -> int:
    """Tokens times price per million tokens, summed and rounded up (LLM-008.a)."""
    total = tokens_in * (price_in_micro or 0) + tokens_out * (price_out_micro or 0)
    return -(-total // TOKENS_PER_PRICE)


def check_currency(text: str) -> str:
    code = text.strip().upper()
    if len(code) != 3 or not code.isalpha() or not code.isascii():
        raise ValueError("the currency is a three-letter ISO 4217 code, such as USD or EUR")
    return code
