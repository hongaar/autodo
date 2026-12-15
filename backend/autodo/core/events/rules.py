"""What an event may hold, its fingerprint and the weeks it falls in (EVT-001, EVT-003, EVT-010)."""

from __future__ import annotations

import hashlib
import re
from collections.abc import Iterable
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from autodo.ports.events import Event, EventState, When

EVENT_KIND = "event"
TITLE_MAX = 120
PLACE_MAX = 200
CREATE, CHANGE, REMOVE = "event.create", "event.change", "event.remove"
CLOCK = re.compile(r"^([01]?\d|2[0-3]):([0-5]\d)$")


class EventRejected(Exception):
    """An event that breaks EVT-001 or EVT-010. The message is user-facing; ``field`` names the
    value and ``code`` why, for a screen that holds its own sentences."""

    def __init__(self, message: str, field: str = "event", code: str = "invalid") -> None:
        super().__init__(message)
        self.field = field
        self.code = code


def zone(name: str) -> ZoneInfo:
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        raise EventRejected(f"there is no time zone {name}", "time_zone") from None


def check_title(raw: str) -> str:
    title = " ".join(raw.split())
    if not title:
        raise EventRejected("an event needs a title", "title", "missing")
    if len(title) > TITLE_MAX:
        raise EventRejected(f"a title has at most {TITLE_MAX} characters", "title", "too_long")
    return title


def check_place(raw: str | None) -> str | None:
    place = " ".join((raw or "").split())
    if len(place) > PLACE_MAX:
        raise EventRejected(f"a place has at most {PLACE_MAX} characters", "place", "too_long")
    return place or None


def parse_day(raw: str) -> date:
    try:
        return date.fromisoformat(raw.strip())
    except ValueError:
        raise EventRejected("a date looks like 2026-12-09", "day") from None


def _moment(raw: str, day: date, tz: ZoneInfo, field: str) -> datetime:
    """``16:00`` on ``day``, or a whole local time ``2026-12-10T09:00``, in ``tz``."""
    text = raw.strip()
    clock = CLOCK.match(text)
    if clock:
        local = datetime.combine(day, time(int(clock[1]), int(clock[2])))
    else:
        try:
            local = datetime.fromisoformat(text)
        except ValueError:
            raise EventRejected("a time looks like 16:00", field) from None
        if local.tzinfo is not None:
            return local.astimezone(tz)
    return local.replace(tzinfo=tz)


def check_when(day: str, start: str | None, end: str | None, zone_name: str) -> When:
    """An all-day date, or a start and an end after it, in ``zone_name`` (EVT-001, EVT-010)."""
    on = parse_day(day)
    tz = zone(zone_name)
    if not (start or "").strip():
        if (end or "").strip():
            raise EventRejected("an event with an end time needs a start time", "start", "missing")
        return When(on, zone=zone_name)
    starts = _moment(str(start), on, tz, "start")
    ends = _moment(str(end), on, tz, "end") if (end or "").strip() else starts + timedelta(hours=1)
    if ends <= starts:
        raise EventRejected("an event ends after it starts", "end", "too_small")
    return When(starts.date(), starts, ends, zone_name)


def normalise(title: str) -> str:
    return " ".join(re.sub(r"[^\w\s]", " ", title.casefold()).split())


def fingerprint(source_item: int, title: str, when: When) -> str:
    """One event per happening of a source (EVT-003)."""
    start = when.starts_at.isoformat() if when.starts_at is not None else when.day.isoformat()
    raw = f"{source_item}|{normalise(title)}|{start}"
    return hashlib.sha256(raw.encode()).hexdigest()[:32]


def monday(day: date) -> date:
    return day - timedelta(days=day.weekday())


def week_of(year: int, week: int) -> date:
    """The Monday of ISO week ``week`` of ``year``."""
    try:
        return date.fromisocalendar(year, week, 1)
    except ValueError:
        raise EventRejected("there is no such week", "week") from None


MATCH_DAYS = 14


def same_happening(events: Iterable[Event], title: str, day: date) -> Event | None:
    """The live event that a later source moves or cancels: the same title within 14 days of its
    start (EVT-005)."""
    wanted = normalise(title)
    close = [
        e
        for e in events
        if e.state is not EventState.DISMISSED
        and normalise(e.title) == wanted
        and abs((e.when.day - day).days) <= MATCH_DAYS
    ]
    return min(close, key=lambda e: abs((e.when.day - day).days), default=None)
