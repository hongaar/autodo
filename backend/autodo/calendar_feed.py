"""Each user's calendar feed (tasks/calendar-export; design D5, D6).

A feed is authorised by its URL: a random token, shown once, of which only a SHA-256 hash is
stored (CAL-001). The feed holds open todos with a due date and deadlines that
have no open todo and are not sensitive, as all-day events (CAL-003), and planned events
(CAL-004), and nothing else.
"""

from __future__ import annotations

import hashlib
import json
import secrets
from collections.abc import Callable, Generator
from contextlib import contextmanager
from dataclasses import dataclass, replace
from datetime import datetime
from typing import TYPE_CHECKING

from autodo.adapters.calendar.ics_feed import IcsFeed
from autodo.core import redaction
from autodo.ports.calendar import CalendarEntry, CalendarSink
from autodo.ports.events import EventState
from autodo.ports.todos import TodoState

if TYPE_CHECKING:
    from autodo.adapters.sqlite.store import SqliteSession
    from autodo.instance import Instance

TOKEN_BYTES = 32
NAME = "autodo"
PLAIN_TITLE = "autodo"
"""The one title of every event in a public feed with plain titles (CAL-007)."""


class FeedRefused(Exception):
    """A feed change a user may not make. The message is user-facing."""


class KeyNeeded(FeedRefused):
    """The public feed needs a Tailscale auth key first (CAL-010)."""


FEED_PORT = 8443
"""The public port Funnel publishes the feed-only listener on (CAL-009)."""
TAILNET_PORT = 443
"""The port the app is served on to the tailnet, never through Funnel (WEB-006)."""


@dataclass(frozen=True, slots=True)
class Published:
    """What Tailscale publishes: the public feed (CAL-009, CAL-011) and the app on the tailnet
    (WEB-006, WEB-007)."""

    host: str | None = None
    """The device's ``ts.net`` name once it is up, e.g. ``autodo.example-tailnet.ts.net``."""
    problem: str | None = None
    """Why it is not up: ``no_key``, ``key_refused``, ``funnel_not_allowed``, ``offline``,
    ``starting``."""
    feed: bool = False
    """Funnel publishes the feed-only listener."""
    tailnet: bool = False
    """The app is served to the tailnet."""

    @property
    def feed_host(self) -> str | None:
        """Where the public feed is on the internet, ``<ts.net name>:8443`` (CAL-009)."""
        return f"{self.host}:{FEED_PORT}" if self.host and self.feed else None

    @property
    def tailnet_url(self) -> str | None:
        """The app's address on the tailnet (WEB-006)."""
        return f"https://{self.host}" if self.host and self.tailnet else None


@dataclass(frozen=True, slots=True)
class FeedStatus:
    on: bool
    scope_ids: list[int] | None
    """The chosen scopes; ``None`` for all."""
    last_fetch_at: datetime | None = None
    last_fetch_client: str | None = None
    public: bool = False
    """Also served by the feed-only listener, for Proton or Google Calendar (CAL-005)."""
    plain_titles: bool = False
    """Only "autodo" as the title in the public feed (CAL-007)."""


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class CalendarService:
    def __init__(self, instance: Instance, sink: CalendarSink | None = None) -> None:
        self.instance = instance
        self.sink: CalendarSink = sink or IcsFeed()
        self._changed: list[Callable[[], None]] = []
        self.published: Callable[[], Published] = lambda: Published(problem="offline")
        """Set by the runtime to the Tailscale publisher's state (CAL-009)."""

    def on_public_change(self, listener: Callable[[], None]) -> None:
        """Called when a public feed may have been turned on or off; the listener follows."""
        self._changed.append(listener)

    def _public_changed(self) -> None:
        for listener in self._changed:
            listener()

    def tailscale_changed(self) -> None:
        """Something Tailscale serves changed: the feed, or "Open on your tailnet" (WEB-006)."""
        self._public_changed()

    def any_public(self) -> bool:
        """Whether any user's public feed is on, so the feed-only listener runs (CAL-005.b)."""
        with self._session() as session:
            return session.any_public_calendar_feed()

    # ── the Tailscale key (CAL-010) ─────────────────────────────────────────
    def has_tailscale_key(self) -> bool:
        return self.tailscale_key() is not None

    def tailscale_key(self) -> str | None:
        """The stored key, for the publisher only: never in an answer, log or audit (CAL-010.b)."""
        with self._session() as session:
            key = session.tailscale_key()
        if key is not None:
            redaction.register(key)
        return key

    def set_tailscale_key(self, user: str, key: str | None) -> None:
        """Store, replace or remove the key; audited without the key (CAL-010)."""
        key = key.strip() if key else None
        if key:
            redaction.register(key)
        at = self.instance.attribution(f"user:{user}")
        with self._session() as session:
            session.set_tailscale_key(key or None, at)
            code = "calendar.key_set" if key else "calendar.key_removed"
            session.add_event(at, "calendar", code, subject=user)
        self._public_changed()

    # ── paused from Connections (CAL-013) ────────────────────────────────────
    def paused(self) -> bool:
        """Whether the public feed is off the internet for everyone, links and key kept."""
        with self._session() as session:
            return session.public_feed_paused()

    def set_paused(self, user: str, paused: bool) -> None:
        """Pause the public feed for everyone, or turn it on again with the same links; audited."""
        at = self.instance.attribution(f"user:{user}")
        with self._session() as session:
            if session.public_feed_paused() == paused:
                return
            session.set_public_feed_paused(paused)
            code = "calendar.paused" if paused else "calendar.resumed"
            session.add_event(at, "calendar", code, subject=user)
        self._public_changed()

    def register_secrets(self) -> None:
        self.tailscale_key()

    @contextmanager
    def _session(self) -> Generator[SqliteSession]:
        with self.instance.store.session() as session:
            yield session

    # ── the feed's URL (CAL-001) ────────────────────────────────────────────
    def status(self, user: str) -> FeedStatus:
        with self._session() as session:
            row = session.calendar_feed(user)
        if row is None:
            return FeedStatus(False, None)
        m = row._mapping  # pyright: ignore[reportPrivateUsage]
        ids = json.loads(m["scope_ids"]) if m["scope_ids"] else None
        fetched = m["last_fetch_at"]
        return FeedStatus(
            True,
            [int(i) for i in ids] if ids else None,
            datetime.fromisoformat(fetched) if fetched else None,
            m["last_fetch_client"],
            bool(m["public"]),
            bool(m["plain_titles"]),
        )

    def new_url(self, user: str) -> str:
        """Turn the feed on, or replace its URL; returns the token, which is not kept."""
        token = secrets.token_urlsafe(TOKEN_BYTES)
        old = self.status(user)
        scopes = json.dumps(old.scope_ids) if old.scope_ids else None
        at = self.instance.attribution(f"user:{user}")
        with self._session() as session:
            session.set_calendar_feed(
                user, token_hash(token), scopes, at.at, old.public, old.plain_titles
            )
            code = "calendar.new_url" if old.on else "calendar.on"
            session.add_event(at, "calendar", code, subject=user)
        return token

    def turn_off(self, user: str) -> None:
        if not self.status(user).on:
            return
        at = self.instance.attribution(f"user:{user}")
        with self._session() as session:
            session.set_calendar_feed(user, None, None, at.at)
            session.add_event(at, "calendar", "calendar.off", subject=user)
        self._public_changed()

    def set_public(self, user: str, public: bool, plain_titles: bool) -> None:
        """Turn the public feed on or off, and its plain titles; audited (CAL-005, CAL-007).

        Turning it on needs a Tailscale key (CAL-010): :class:`KeyNeeded` without one.
        """
        old = self.status(user)
        if not old.on:
            raise FeedRefused("turn the calendar feed on first")
        if public and not old.public and not self.has_tailscale_key():
            raise KeyNeeded("paste a Tailscale auth key first")
        at = self.instance.attribution(f"user:{user}")
        with self._session() as session:
            session.set_calendar_public(user, public, plain_titles)
            if public != old.public:
                code = "calendar.public_on" if public else "calendar.public_off"
                session.add_event(at, "calendar", code, subject=user)
            if plain_titles != old.plain_titles:
                code = "calendar.plain_on" if plain_titles else "calendar.plain_off"
                session.add_event(at, "calendar", code, subject=user)
        self._public_changed()

    def set_scopes(self, user: str, scope_ids: list[int]) -> None:
        if not self.status(user).on:
            raise FeedRefused("turn the calendar feed on first")
        known = {s.id for s in self.instance.scopes.scopes()}
        chosen = sorted({i for i in scope_ids if i in known})
        at = self.instance.attribution(f"user:{user}")
        names = {s.id: s.name for s in self.instance.scopes.scopes()}
        with self._session() as session:
            session.set_calendar_scopes(user, json.dumps(chosen) if chosen else None)
            code = "calendar.areas" if chosen else "calendar.all_areas"
            facts = {"areas": ", ".join(names[i] for i in chosen)}
            session.add_event(at, "calendar", code, facts, user)

    # ── serving (CAL-002, CAL-003) ──────────────────────────────────────────
    def fetch(
        self, token: str, client: str | None, base: str, public: bool = False
    ) -> bytes | None:
        """The calendar for a feed token, or ``None`` for an unknown or replaced one.

        ``public``: asked through the feed-only listener, which serves only a public feed
        (CAL-006), with plain titles when the user chose them (CAL-007).
        """
        with self._session() as session:
            row = session.calendar_feed_by_hash(token_hash(token))
        if row is None:
            return None
        m = row._mapping  # pyright: ignore[reportPrivateUsage]
        if public and not m["public"]:
            return None
        user = str(m["user_name"])
        ids = json.loads(m["scope_ids"]) if m["scope_ids"] else None
        now = self.instance.clock()
        at = self.instance.attribution(f"user:{user}")
        with self._session() as session:
            session.calendar_fetched(user, now, client)
            code = "calendar.fetched_public" if public else "calendar.fetched"
            session.add_event(at, "calendar", code, {"name": user, "client": client}, user)
        return self.render(ids, base, plain=public and bool(m["plain_titles"]))

    def is_public(self, token: str) -> bool:
        """Whether a token is a public feed's, before the listener counts or audits it (CAL-015)."""
        with self._session() as session:
            row = session.calendar_feed_by_hash(token_hash(token))
        return row is not None and bool(row._mapping["public"])  # pyright: ignore[reportPrivateUsage]

    def entries(self, chosen: list[int] | None, base: str) -> list[CalendarEntry]:
        ids = set(chosen) if chosen else None
        names = {s.id: s.name for s in self.instance.scopes.scopes()}
        uid = self.instance.instance_id
        found: list[CalendarEntry] = []
        for todo in self.instance.todos.todos(sorted(ids) if ids is not None else None):
            if todo.state is not TodoState.OPEN or todo.due is None:
                continue
            found.append(
                CalendarEntry(
                    f"todo-{todo.item_id}@{uid}",
                    todo.due,
                    todo.title,
                    names.get(todo.scope_id, "?"),
                    f"{base}/card/todo:{todo.item_id}",
                    todo.lead_days,
                )
            )
        with_todo = self.instance.deadlines.open_todos()
        for d in self.instance.deadlines.deadlines(sorted(ids) if ids is not None else None):
            if d.sensitive or d.fact_id in with_todo:
                continue
            found.append(
                CalendarEntry(
                    f"deadline-{d.fact_id}@{uid}",
                    d.due,
                    d.title,
                    names.get(d.scope_id, "?"),
                    f"{base}/",
                    d.lead_days,
                )
            )
        found += self._events(ids, names, base)
        return sorted(found, key=lambda e: (e.day, e.summary, e.uid))

    def _events(
        self, ids: set[int] | None, names: dict[int, str], base: str
    ) -> list[CalendarEntry]:
        """Planned events, in their own time zone (CAL-004)."""
        uid = self.instance.instance_id
        with self._session() as session:
            found = session.calendar_events(
                scope_ids=sorted(ids) if ids is not None else None,
                states=[EventState.PLANNED],
            )
        return [
            CalendarEntry(
                f"event-{e.item_id}@{uid}",
                e.when.day,
                e.title,
                names.get(e.scope_id, "?"),
                f"{base}/calendar?event={e.item_id}",
                None,
                e.when.starts_at,
                e.when.ends_at,
                e.when.zone if e.when.starts_at is not None else None,
                e.place,
                e.when.last,
            )
            for e in found
        ]

    def render(self, chosen: list[int] | None, base: str, plain: bool = False) -> bytes:
        entries = self.entries(chosen, base)
        if plain:
            entries = [replace(e, summary=PLAIN_TITLE, place=None) for e in entries]
        return self.sink.render(entries, NAME, self.instance.clock())
