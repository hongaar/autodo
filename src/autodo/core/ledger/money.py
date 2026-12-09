"""Money as integer minor units with an ISO 4217 currency (constitution P10, LED-009).

Amounts arrive as decimal text (``-123.45``) and become a signed ``int`` of minor units, using the
currency's own number of decimals. No float is ever involved: parsing goes through ``Decimal``
and formatting uses integer arithmetic only.
"""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation

AMOUNT = re.compile(r"^[+-]?\d+(\.\d+)?$")

# Active ISO 4217 codes and their minor-unit exponents. Codes not listed here are refused.
_ZERO = "BIF CLP DJF GNF ISK JPY KMF KRW PYG RWF UGX UYI VND VUV XAF XOF XPF"
_THREE = "BHD IQD JOD KWD LYD OMR TND"
_FOUR = "CLF UYW"
_TWO = (
    "AED AFN ALL AMD ANG AOA ARS AUD AWG AZN BAM BBD BDT BGN BMD BND BOB BOV BRL BSD BTN BWP BYN "
    "BZD CAD CDF CHE CHF CHW CNY COP COU CRC CUP CVE CZK DKK DOP DZD EGP ERN ETB EUR FJD FKP GBP "
    "GEL GHS GIP GMD GTQ GYD HKD HNL HTG HUF IDR ILS INR IRR JMD KES KGS KHR KPW KYD KZT LAK LBP "
    "LKR LRD LSL MAD MDL MGA MKD MMK MNT MOP MRU MUR MVR MWK MXN MXV MYR MZN NAD NGN NIO NOK NPR "
    "NZD PAB PEN PGK PHP PKR PLN QAR RON RSD RUB SAR SBD SCR SDG SEK SGD SHP SLE SOS SRD SSP STN "
    "SVC SYP SZL THB TJS TMT TOP TRY TTD TWD TZS UAH USD USN UYU UZS VED VES WST XCD XCG YER ZAR "
    "ZMW ZWG"
)
EXPONENTS: dict[str, int] = {
    **dict.fromkeys(_TWO.split(), 2),
    **dict.fromkeys(_ZERO.split(), 0),
    **dict.fromkeys(_THREE.split(), 3),
    **dict.fromkeys(_FOUR.split(), 4),
}


# A decimal comma with optional dots between thousands (``-1.234,56``, ``0,15``, ``6,5%``), and a
# number with two or more thousands dots and no decimals (``1.234.567``).
_COMMA = re.compile(r"^([+-]?)(\d{1,3}(?:\.\d{3})+|\d+),(\d+)(%?)$")
_GROUPED = re.compile(r"^[+-]?\d{1,3}(?:\.\d{3}){2,}%?$")


def plain_decimal(text: str, decimal_comma: bool) -> str:
    """Typed text as a plain decimal with a point, for the parsers here and in the other modules
    (LNG-007). With ``decimal_comma`` (a Dutch instance), ``1.234,56`` becomes ``1234.56``, while
    ``1234.56`` and a lone dot as in ``1.234`` stay as they are: a single dot is a decimal point,
    never a guess at thousands. Text that fits no pattern is returned unchanged, so the parser
    refuses it.
    """
    stripped = text.strip()
    if not decimal_comma:
        return stripped
    found = _COMMA.match(stripped)
    if found is not None:
        sign, whole, part, percent = found.groups()
        return f"{sign}{whole.replace('.', '')}.{part}{percent}"
    if _GROUPED.match(stripped):
        return stripped.replace(".", "")
    return stripped


class MoneyRejected(ValueError):
    """An amount or currency that cannot be money. The message is user-facing."""


def exponent(currency: str) -> int:
    """The number of decimals of ``currency``; an unknown code is refused."""
    found = EXPONENTS.get(currency.strip().upper())
    if found is None:
        raise MoneyRejected(f"“{currency}” is not an ISO 4217 currency code")
    return found


def to_minor(amount: str, currency: str) -> int:
    """``123.45`` ``EUR`` → ``12345``; ``1500`` ``JPY`` → ``1500`` (LED-009.a/b).

    Trailing zeros beyond the currency's decimals are allowed (``1.230`` ``EUR``); a significant
    digit beyond them is refused, never rounded.
    """
    places = exponent(currency)
    text = amount.strip()
    if not AMOUNT.match(text):
        raise MoneyRejected(f"“{amount}” is not an amount like 123.45")
    try:
        value = Decimal(text)
    except InvalidOperation:  # pragma: no cover - the pattern already rules this out
        raise MoneyRejected(f"“{amount}” is not an amount like 123.45") from None
    scaled = value.scaleb(places)
    if scaled != scaled.to_integral_value():
        raise MoneyRejected(f"{text} has more decimals than {currency.strip().upper()} allows")
    return int(scaled)


def to_text(minor: int, currency: str) -> str:
    """``-12345`` ``EUR`` → ``-123.45``; the inverse of :func:`to_minor` (LED-009.c)."""
    places = exponent(currency)
    sign = "-" if minor < 0 else ""
    whole, part = divmod(abs(minor), 10**places)
    return f"{sign}{whole}" + (f".{part:0{places}d}" if places else "")
