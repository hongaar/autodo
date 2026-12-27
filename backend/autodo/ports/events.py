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
    last: date | None = None
    """The last day of an all-day event over several days: a stay, a trip (EVT-013)."""

    @property
    def all_day(self) -> bool:
        return self.starts_at is None

    @property
    def last_day(self) -> date:
        """The day it ends: its last day, or its only day."""
        return self.last or self.day

    @property
    def days(self) -> int:
        return (self.last_day - self.day).days + 1

    def spans(self, day: date) -> bool:
        return self.day <= day <= self.last_day


@dataclass(frozen=True, slots=True)
class AtHand:
    """What to have at hand for an event (EVT-014): a note, values to copy and one link."""

    note: str | None = None
    copy: tuple[tuple[str, str], ...] = ()
    link: str | None = None
    link_label: str | None = None

    def __bool__(self) -> bool:
        return bool(self.note or self.copy or self.link)


@dataclass(frozen=True, slots=True)
class FileRef:
    """What a calendar file knows an event by (EVT-017)."""

    uid: str
    """Its own id; for one date of a repeating event, followed by that date."""
    sequence: int
    """Raised by the organiser with every real change."""
    content: str
    """A digest of its times and place in the file, to see that nothing changed (EVT-018)."""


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
    at_hand: AtHand = AtHand()
    file: FileRef | None = None


@dataclass(frozen=True, slots=True)
class EventValues:
    """What a change writes: every field of an event a tool may change."""

    title: str
    when: When
    place: str | None
    state: EventState
    todo_id: int | None = None
    at_hand: AtHand = AtHand()
    file: FileRef | None = None
