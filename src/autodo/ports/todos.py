"""Todo records (tasks/todos)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum

DEFAULT_LEAD_DAYS = 7


class RepeatUnit(StrEnum):
    DAY = "day"
    WEEK = "week"
    MONTH = "month"
    YEAR = "year"


@dataclass(frozen=True, slots=True)
class Repeat:
    """A todo repeats every ``every`` ``unit`` s, counted from ``start`` (TDO-007)."""

    unit: RepeatUnit
    every: int
    start: date
    n: int = 0
    """Which todo of the series this is: the first is 0."""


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
    lead_days: int = DEFAULT_LEAD_DAYS
    """How many days before its due date the todo comes up (TDO-006)."""
    repeat: Repeat | None = None
    next_todo: int | None = None
    """The next todo of its series, created when this one was marked done (TDO-008)."""
    updated_at: datetime | None = None
    dismiss_reason: str | None = None
    """Why a user dismissed it (TDO-009): a key of ``DISMISS_REASONS``, or none."""

    @property
    def closed(self) -> bool:
        return self.state is not TodoState.OPEN
