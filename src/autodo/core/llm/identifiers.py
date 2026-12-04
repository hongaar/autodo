"""Checksums of hard identifiers (RED-001). The guardrail lint uses the same functions."""

from __future__ import annotations

# ISO 13616 IBAN lengths for the countries we are likely to see.
IBAN_LENGTHS = {
    "AT": 20,
    "BE": 16,
    "CH": 21,
    "DE": 22,
    "DK": 18,
    "ES": 24,
    "FI": 18,
    "FR": 27,
    "GB": 22,
    "IE": 22,
    "IT": 27,
    "LT": 20,
    "LU": 20,
    "NL": 18,
    "NO": 15,
    "PL": 28,
    "PT": 25,
    "SE": 24,
}
IBAN_MIN = 15
IBAN_MAX = 34


def iban_is_valid(iban: str) -> bool:
    """ISO 13616 mod-97 check."""
    if not IBAN_MIN <= len(iban) <= IBAN_MAX or not iban.isalnum() or not iban.isascii():
        return False
    if not iban[:2].isalpha() or not iban[:2].isupper() or not iban[2:4].isdigit():
        return False
    rearranged = iban[4:] + iban[:4]
    digits = "".join(str(int(ch, 36)) for ch in rearranged)
    return int(digits) % 97 == 1


def bsn_is_valid(number: str) -> bool:
    """Dutch 11-proef for BSNs."""
    if len(number) != 9 or not number.isdigit() or number == "000000000":
        return False
    total = sum(int(d) * w for d, w in zip(number[:8], range(9, 1, -1), strict=True))
    total -= int(number[8])
    return total % 11 == 0


def luhn_is_valid(number: str) -> bool:
    """The Luhn check of payment card numbers (13 to 19 digits)."""
    if not 13 <= len(number) <= 19 or not number.isdigit():
        return False
    total = 0
    for index, ch in enumerate(reversed(number)):
        digit = int(ch)
        if index % 2 == 1:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return total % 10 == 0
