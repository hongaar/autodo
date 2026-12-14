"""The file inbox's records (spec ingestion/file-inbox)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

UPLOAD = "upload"
CLOUD_FOLDER = "cloud folder"


class InboxState(StrEnum):
    """What became of an inbox file (INB-005, INB-007)."""

    WAITING = "waiting"
    FILED = "filed"
    IMPORTED = "imported"
    NEEDS_REVIEW = "needs review"
    FAILED = "failed"
    DUPLICATE = "duplicate"


@dataclass(frozen=True, slots=True)
class InboxFile:
    """One file that came in through the inbox (INB-001), with the item that holds it."""

    item_id: int
    scope_id: int
    name: str
    origin: str
    path: str | None
    uploaded_by: str | None
    size: int
    modified: str | None
    sha256: str
    mime: str
    received_at: datetime
    detect: bool
    state: InboxState
    reason: str | None
    duplicate_of: int | None
    action_id: int | None
    needs_review: str | None = None
