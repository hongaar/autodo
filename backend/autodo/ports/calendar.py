"""Calendar entries and the port that writes them (tasks/calendar-export, design D6)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol


@dataclass(frozen=True, slots=True)
class CalendarEntry:
    """An all-day event: a todo or a deadline (CAL-003). Nothing else goes in."""

    uid: str
    day: date
    summary: str
    scope: str
    url: str
    alarm_days: int


class CalendarSink(Protocol):
    def render(self, entries: list[CalendarEntry], name: str, stamp: datetime) -> bytes:
        """The entries as one calendar document."""
        ...
