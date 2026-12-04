"""Fact and rule texts, and when a fact is sensitive (MEM-001, MEM-002, MEM-004, design D8)."""

from __future__ import annotations

from autodo.core.llm.redaction import RULES

TEXT_MAX = 1000
CONTAINS_IDENTIFIER = "contains an identifier"


class MemoryRejected(Exception):
    """A memory change that may not be made. The message is user-facing."""


def check_text(text: str, what: str = "a fact") -> str:
    text = " ".join(text.split())
    if not text:
        raise MemoryRejected(f"{what} needs a text")
    if len(text) > TEXT_MAX:
        raise MemoryRejected(f"{what} has at most {TEXT_MAX} characters")
    return text


def has_identifier(text: str) -> bool:
    """Whether a redaction pattern rule (RED-001) finds anything in ``text``."""
    return any(find(text) for _kind, find in RULES)


def sensitivity(text: str, asked: bool) -> bool:
    """A fact holding an identifier is sensitive whatever was asked (MEM-004.b)."""
    return asked or has_identifier(text)
