"""Document records (documents/archive)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime


@dataclass(frozen=True, slots=True)
class Document:
    item_id: int
    scope_id: int
    title: str
    doc_type: str
    date: date | None
    counterparty: str | None
    amount_minor: int | None
    currency: str | None
    end_date: date | None
    source_item: int
    file_key: str
    filename: str
    mime: str
    object_sha: str
    size: int
    review: str | None
    call_id: str | None
    model: str | None
    created_at: datetime
    folder_id: int | None = None
    """The folder it sits in; ``None`` is the scope's root, ``Unsorted`` (ARC-006)."""
    ocr_sha: str | None = None
    """The OCRed PDF, a second object next to the original (ARC-010)."""

    @property
    def finance_candidate(self) -> bool:
        """Invoices wait for the finance slice (ARC-001)."""
        return self.doc_type == "invoice"


@dataclass(frozen=True, slots=True)
class DocumentFields:
    """The fields a workload or a user sets on a document (ARC-003, ARC-005)."""

    doc_type: str = "other"
    title: str = ""
    date: date | None = None
    counterparty: str | None = None
    amount_minor: int | None = None
    currency: str | None = None
    end_date: date | None = None


@dataclass(frozen=True, slots=True)
class Folder:
    """A folder of a scope's archive (ARC-006); a subject folder has no name of its own."""

    id: int
    scope_id: int
    parent_id: int | None
    name: str | None
    subject_id: int | None = None
