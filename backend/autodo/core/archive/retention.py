"""How long business records are kept (P13, ARC-012).

Invoices, receipts and statements are kept until 31 December of the seventh year after their
date, the Dutch fiscal *bewaarplicht*; without a date, the filing date counts. The date is
computed when it is needed, so a corrected type or date counts at once.
"""

from __future__ import annotations

from datetime import date

from autodo.ports.archive import Document

BUSINESS = ("invoice", "receipt", "statement")
YEARS = 7


def keep_until(document: Document) -> date | None:
    """The last day a business record must be kept; ``None`` for other documents."""
    if document.doc_type not in BUSINESS:
        return None
    base = document.date or document.created_at.date()
    return date(base.year + YEARS, 12, 31)


def kept(document: Document, today: date) -> date | None:
    """The keep-until date while it still holds, else ``None``."""
    until = keep_until(document)
    return until if until is not None and today <= until else None
