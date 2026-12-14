"""Secret values never reach output (constitution P2).

Every secret read in this process is registered here; :func:`redact` and the logging filter
replace each registered value with ``[secret]``.
"""

from __future__ import annotations

import logging

PLACEHOLDER = "[secret]"
MIN_LENGTH = 4  # shorter values would redact ordinary text
_secrets: set[str] = set()


def register(value: str) -> None:
    if len(value) >= MIN_LENGTH:
        _secrets.add(value)


def forget_all() -> None:
    """Clear the registry (tests only)."""
    _secrets.clear()


def redact(text: str) -> str:
    for value in sorted(_secrets, key=len, reverse=True):
        text = text.replace(value, PLACEHOLDER)
    return text


class SecretRedactingFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        cleaned = redact(message)
        if cleaned != message:
            record.msg = cleaned
            record.args = None
        if record.exc_info and not record.exc_text:
            record.exc_text = logging.Formatter().formatException(record.exc_info)
        if record.exc_text:
            record.exc_text = redact(record.exc_text)
        return True
