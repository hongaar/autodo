"""The search index's records (assistant/search, design D2).

The index is derived data: every entry is built from an item and can be built again (SRH-002).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import StrEnum


class EntryKind(StrEnum):
    """What a result is (SRH-001)."""

    DOCUMENT = "document"
    TODO = "todo"
    DEADLINE = "deadline"
    FACT = "fact"
    RULE = "rule"
    SUBJECT = "subject"
    MAIL = "mail"
    EPISODE = "episode"
    """Not an item: its entry is keyed by the negated episode id (design D1 of
    search-mail-episodes-conversations)."""
    CONVERSATION = "conversation"
    TRANSACTION = "transaction"
    """A payment on a bank account: its counterparty, description, amount and date (SRH-013)."""


@dataclass(frozen=True, slots=True)
class SearchEntry:
    """One item in the index."""

    item_id: int
    kind: EntryKind
    scope_id: int
    title: str
    names: str
    """Aliases, counterparty, key label, type: matched above body text (SRH-003)."""
    body: str
    """Notes, fact text and value, a file's text."""
    terms: str
    """Amount and date tokens (``a12345``, ``d20270120``) so typed amounts and dates match."""
    on_date: date | None
    subject_id: int | None
    """The subject a fact or deadline is about, or the subject itself (SRH-018)."""
    sensitive: bool
    embed_text: str
    """The text its vector is made from: title, fields, the start of its text (SRH-009)."""
    user: str | None = None
    """The user a conversation belongs to; only that user finds it (SRH-010)."""


@dataclass(frozen=True, slots=True)
class EntryRow:
    """An indexed entry as read back for a result."""

    item_id: int
    kind: EntryKind
    scope_id: int
    title: str
    on_date: date | None
    subject_id: int | None
    sensitive: bool
    body_start: str


@dataclass(frozen=True, slots=True)
class Filters:
    """The facets a search is narrowed by (SRH-018); ``None`` is not narrowed."""

    kind: EntryKind | None = None
    scope_ids: frozenset[int] | None = None
    """The scope and the scopes inside it."""
    subject_id: int | None = None
    include_sensitive: bool = True
    """``False`` for the read tool (SRH-007)."""
    user: str | None = None
    """The user searching: only their conversations are kept, none without a user (SRH-010)."""
    exclude: frozenset[int] = frozenset()
    """Entries left out, such as the conversation ``search.find`` is called from (SRH-010.b)."""
