"""Todo records (tasks/todos)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum


class TodoState(StrEnum):
    OPEN = "open"
    DONE = "done"
    DISMISSED = "dismissed"


@dataclass(frozen=True, slots=True)
class Todo:
    item_id: int
    scope_id: int
    title: str
    notes: str | None
    due: date | None
    state: TodoState
    source: str
    """``user``, or the workload that proposed it (TDO-001)."""
    call_id: str | None
    created_at: datetime
    closed_at: datetime | None = None

    @property
    def closed(self) -> bool:
        return self.state is not TodoState.OPEN
