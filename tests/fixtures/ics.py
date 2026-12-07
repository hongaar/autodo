"""Calendar text read back with ``icalendar``, as plain values (tasks/calendar-export)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any, cast

from icalendar import Calendar


@dataclass(frozen=True)
class Event:
    uid: str
    summary: str
    start: date
    end: date
    description: str
    keys: frozenset[str]
    alarms: tuple[timedelta, ...]


def events(data: bytes) -> list[Event]:
    """The ``VEVENT`` s of a calendar, in order; fails unless it parses as iCalendar."""
    calendar = cast(Any, Calendar.from_ical(data))
    found: list[Event] = []
    for e in calendar.walk("VEVENT"):
        found.append(
            Event(
                str(e["UID"]),
                str(e["SUMMARY"]),
                e["DTSTART"].dt,
                e["DTEND"].dt,
                str(e["DESCRIPTION"]),
                frozenset(str(k) for k in e),
                tuple(a["TRIGGER"].dt for a in e.walk("VALARM")),
            )
        )
    return found
