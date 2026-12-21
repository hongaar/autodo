"""The Calendar (EVT-006 to EVT-012, CAL-001): one week of events and what is due, the event
sheet, and the calendar app link. Every change answers with the week as it is now (EVT-006)."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from autodo.adapters.web.api.contracts import AreaQuery, Endpoint, Model, Money
from autodo.adapters.web.api.contracts._common import EventLine, FromMail, Link
from autodo.adapters.web.api.contracts.today import Card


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


class CopyValue(Model):
    """A value to copy, with its label (EVT-014)."""

    label: str
    value: str


class AtHand(Model):
    """What to have at hand for an event (EVT-014)."""

    note: str | None
    copy_values: list[CopyValue]
    link: str | None
    link_label: str | None


class Event(Model):
    """An opened event (EVT-008)."""

    event: EventLine
    at_hand: AtHand
    time_zone: str
    sources: list[Link]
    """The mail and papers it came from, oldest first."""
    mail: FromMail | None
    """The first mail it came from, to show inside the sheet."""
    questions: list[Card]
    """The question cards on Today about it, answered right there (BRF-025)."""
    todos: list[Card]
    """The open todos that go with it, as cards (EVT-008.d)."""


class NewEvent(Model):
    """A new event by hand (EVT-009)."""

    title: str
    day: date
    last_day: date | None = None
    start: str | None = None
    end: str | None = None
    place: str | None = None
    area: int | None = None
    """The area in view; the default area when ``None``."""


class EventChange(Model):
    """What Change sets on an event (EVT-008); a field left out stays as it is."""

    title: str | None = None
    day: date | None = None
    last_day: date | None = None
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
    public: bool
    """Also for Proton or Google Calendar, through the feed-only listener (CAL-005)."""
    plain_titles: bool
    """Only "autodo" as the title in the public feed (CAL-007)."""
    has_key: bool
    """Whether a Tailscale auth key is stored; without one, turning it on asks for it (CAL-010)."""
    public_host: str | None
    """The ``ts.net`` name and port 8443 the public feed is on, once Funnel is up (CAL-009)."""
    public_problem: (
        Literal["no_key", "key_refused", "funnel_not_allowed", "offline", "starting", "paused"]
        | None
    )
    """Why the public feed is not on the internet (CAL-011), or ``paused`` from Connections
    (CAL-013); ``None`` when it is, or is off."""


class FeedUrl(Model):
    """A new link, shown once: only its hash is kept (CAL-001)."""

    url: str
    public_path: str | None
    """The same link's path for Proton or Google Calendar, when the public feed is on (CAL-005).
    The public URL is ``https://<feed.public_host><public_path>`` once Tailscale is up (CAL-009)."""
    feed: Feed


class FeedPublic(Model):
    """Turn the public feed on or off, and its plain titles (CAL-005, CAL-007)."""

    public: bool
    plain_titles: bool = False
    tailscale_key: str | None = None
    """The Tailscale auth key, when none is stored yet (CAL-010); write-only."""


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
    Endpoint("calendar.feed_public", "POST", "/calendar/feed/public", FeedUrl, body=FeedPublic),
]
