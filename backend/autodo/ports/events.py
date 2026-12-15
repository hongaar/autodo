"""Event records (tasks/events)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum


class EventState(StrEnum):
    PLANNED = "planned"
    PROPOSED = "proposed"
    """A Maybe: extracted below the workload's threshold (EVT-004)."""
    CANCELLED = "cancelled"
    DISMISSED = "dismissed"


SHOWN = (EventState.PLANNED, EventState.PROPOSED, EventState.CANCELLED)
"""The states the Calendar, Today and the feed show (EVT-006)."""


@dataclass(frozen=True, slots=True)
class When:
    """When an event happens: an all-day ``day``, or a start and an end in ``zone`` (EVT-010)."""

    day: date
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    zone: str = "UTC"

    @property
    def all_day(self) -> bool:
        return self.starts_at is None


@dataclass(frozen=True, slots=True)
class Event:
    item_id: int
    scope_id: int
    title: str
    when: When
    place: str | None
    state: EventState
    source: str
    """``user``, or the workload that found it."""
    fingerprint: str | None
    created_at: datetime
    updated_at: datetime
    call_id: str | None = None
    todo_id: int | None = None
    """The todo it links to, if any (EVT-001)."""


@dataclass(frozen=True, slots=True)
class EventValues:
    """What a change writes: every field of an event a tool may change."""

    title: str
    when: When
    place: str | None
    state: EventState
    todo_id: int | None = None
