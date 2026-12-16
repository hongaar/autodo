"""Calendar entries and the port that writes them (tasks/calendar-export, design D6)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol


@dataclass(frozen=True, slots=True)
class CalendarEntry:
    """A todo or a deadline as an all-day event (CAL-003), or an event (CAL-004): all day, or
    from ``starts_at`` to ``ends_at`` in ``zone``. Nothing else goes in."""

    uid: str
    day: date
    summary: str
    scope: str
    url: str
    alarm_days: int | None
    """Days before to remind; ``None``: no reminder (an event)."""
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    zone: str | None = None
    place: str | None = None
    last_day: date | None = None
    """The last day of an all-day event over several days (EVT-013.c)."""


class CalendarSink(Protocol):
    def render(self, entries: list[CalendarEntry], name: str, stamp: datetime) -> bytes:
        """The entries as one calendar document."""
        ...
