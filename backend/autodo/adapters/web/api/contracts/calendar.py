"""The Calendar (EVT-006 to EVT-012, CAL-001): one week of events and what is due, the event
sheet, and the calendar app link. Every change answers with the week as it is now (EVT-006)."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from autodo.adapters.web.api.contracts import AreaQuery, Endpoint, Model, Money
from autodo.adapters.web.api.contracts._common import EventLine, FromMail, Link


class WeekQuery(AreaQuery):
    week: str | None = None
    """An ISO week, ``2026-W50``; this week when left out (EVT-012)."""


class DueLine(Model):
    """What is due on a day, without a tick box (EVT-011)."""

    day: date
    kind: Literal["todo", "deadline", "vat"]
    title: str
    what: str | None
    """A deadline's label, or the VAT period's key (``2026-Q4``)."""
    key: str | None
    area: int | None
    card: str | None
    """A todo's card (``todo:12``), which opens in the side sheet (EVT-007.d)."""
    subject: str | None
    """A deadline's subject, for its page."""
    vat: Money | None
    link: Link | None


class Day(Model):
    day: date
    events: list[EventLine]
    """All day first, then by start."""
    due: list[DueLine]


class Week(Model):
    year: int
    number: int
    """The ISO week number."""
    first: date
    last: date
    today: date
    time_zone: str
    """The instance's time zone (EVT-010)."""
    days: list[Day]
    """Monday to Sunday."""


class Event(Model):
    """An opened event (EVT-008)."""

    event: EventLine
    time_zone: str
    sources: list[Link]
    """The mail and papers it came from, oldest first."""
    mail: FromMail | None
    """The first mail it came from, to show inside the sheet."""


class NewEvent(Model):
    """A new event by hand (EVT-009)."""

    title: str
    day: date
    start: str | None = None
    end: str | None = None
    place: str | None = None
    area: int | None = None
    """The area in view; the default area when ``None``."""


class EventChange(Model):
    """What Change sets on an event (EVT-008); a field left out stays as it is."""

    title: str | None = None
    day: date | None = None
    start: str | None = None
    end: str | None = None
    all_day: bool | None = None
    place: str | None = None
    area: int | None = None


class Changed(Model):
    """The answer of a change: the week as it is now, and the action to undo."""

    week: Week
    action: str | None
    event: str | None
    """The event the change made or touched."""


class Feed(Model):
    """The calendar app link (CAL-001, EVT-007.e)."""

    on: bool
    last_fetch_at: datetime | None
    last_fetch_client: str | None
    areas: list[int] | None
    """The areas it holds; ``None`` for all."""


class FeedUrl(Model):
    """A new link, shown once: only its hash is kept (CAL-001)."""

    url: str
    feed: Feed


ENDPOINTS = [
    Endpoint("calendar.week", "GET", "/calendar", Week, query=WeekQuery),
    Endpoint("calendar.event", "GET", "/calendar/events/{event}", Event),
    Endpoint("calendar.add", "POST", "/calendar/events", Changed, query=WeekQuery, body=NewEvent),
    Endpoint(
        "calendar.change",
        "POST",
        "/calendar/events/{event}",
        Changed,
        query=WeekQuery,
        body=EventChange,
    ),
    Endpoint("calendar.keep", "POST", "/calendar/events/{event}/keep", Changed, query=WeekQuery),
    Endpoint(
        "calendar.not_right",
        "POST",
        "/calendar/events/{event}/not-right",
        Changed,
        query=WeekQuery,
    ),
    Endpoint(
        "calendar.cancel", "POST", "/calendar/events/{event}/cancel", Changed, query=WeekQuery
    ),
    Endpoint(
        "calendar.remove", "POST", "/calendar/events/{event}/remove", Changed, query=WeekQuery
    ),
    Endpoint("calendar.undo", "POST", "/calendar/undo/{action}", Changed, query=WeekQuery),
    Endpoint("calendar.feed", "GET", "/calendar/feed", Feed),
    Endpoint("calendar.feed_new", "POST", "/calendar/feed/new", FeedUrl),
    Endpoint("calendar.feed_off", "POST", "/calendar/feed/off", Feed),
]
