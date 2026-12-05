"""Each user's calendar feed and the calendar download (tasks/calendar-export; design D5, D6).

A feed is authorised by its URL: a random token, shown once, of which only a SHA-256 hash is
stored (CAL-001). The feed and the download hold open todos with a due date and deadlines that
have no open todo and are not sensitive, as all-day events, and nothing else (CAL-003).
"""

from __future__ import annotations

import hashlib
import json
import secrets
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING

from autodo.adapters.calendar.ics_feed import IcsFeed
from autodo.core.scopes import tree
from autodo.ports.calendar import CalendarEntry, CalendarSink
from autodo.ports.todos import TodoState

if TYPE_CHECKING:
    from autodo.adapters.sqlite.store import SqliteSession
    from autodo.instance import Instance

TOKEN_BYTES = 32
NAME = "autodo"


class FeedRefused(Exception):
    """A feed change a user may not make. The message is user-facing."""


@dataclass(frozen=True, slots=True)
class FeedStatus:
    on: bool
    scope_ids: list[int] | None
    """The chosen scopes; ``None`` for all."""
    last_fetch_at: datetime | None = None
    last_fetch_client: str | None = None


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class CalendarService:
    def __init__(self, instance: Instance, sink: CalendarSink | None = None) -> None:
        self.instance = instance
        self.sink: CalendarSink = sink or IcsFeed()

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
        )

    def new_url(self, user: str) -> str:
        """Turn the feed on, or replace its URL; returns the token, which is not kept."""
        token = secrets.token_urlsafe(TOKEN_BYTES)
        old = self.status(user)
        scopes = json.dumps(old.scope_ids) if old.scope_ids else None
        at = self.instance.attribution(f"user:{user}")
        with self._session() as session:
            session.set_calendar_feed(user, token_hash(token), scopes, at.at)
            what = "made a new calendar feed URL" if old.on else "turned on the calendar feed"
            session.add_event(at, "calendar", f"{user} {what}", user)
        return token

    def turn_off(self, user: str) -> None:
        if not self.status(user).on:
            return
        at = self.instance.attribution(f"user:{user}")
        with self._session() as session:
            session.set_calendar_feed(user, None, None, at.at)
            session.add_event(at, "calendar", f"{user} turned off the calendar feed", user)

    def set_scopes(self, user: str, scope_ids: list[int]) -> None:
        if not self.status(user).on:
            raise FeedRefused("turn the calendar feed on first")
        known = {s.id for s in self.instance.scopes.scopes()}
        chosen = sorted({i for i in scope_ids if i in known})
        at = self.instance.attribution(f"user:{user}")
        names = {s.id: s.name for s in self.instance.scopes.scopes()}
        with self._session() as session:
            session.set_calendar_scopes(user, json.dumps(chosen) if chosen else None)
            shown = ", ".join(names[i] for i in chosen) if chosen else "all areas"
            session.add_event(at, "calendar", f"{user} set the calendar feed to {shown}", user)

    # ── serving (CAL-002, CAL-003, CAL-004) ─────────────────────────────────
    def fetch(self, token: str, client: str | None, base: str) -> bytes | None:
        """The calendar for a feed token, or ``None`` for an unknown or replaced one."""
        with self._session() as session:
            row = session.calendar_feed_by_hash(token_hash(token))
        if row is None:
            return None
        m = row._mapping  # pyright: ignore[reportPrivateUsage]
        user = str(m["user_name"])
        ids = json.loads(m["scope_ids"]) if m["scope_ids"] else None
        now = self.instance.clock()
        at = self.instance.attribution(f"user:{user}")
        with self._session() as session:
            session.calendar_fetched(user, now, client)
            session.add_event(
                at, "calendar", f"the calendar feed of {user} was fetched by {client or '?'}", user
            )
        return self.render(ids, base)

    def download(self, user: str, scope_ids: list[int] | None, base: str) -> bytes:
        at = self.instance.attribution(f"user:{user}")
        with self._session() as session:
            session.add_event(at, "calendar", f"{user} downloaded the calendar", user)
        return self.render(scope_ids, base, descendants=False)

    def _scope_ids(self, chosen: list[int] | None, descendants: bool) -> set[int] | None:
        if not chosen:
            return None
        if not descendants:
            return set(chosen)
        parent_of = tree.parents(self.instance.scopes.scopes())
        found: set[int] = set()
        for scope_id in chosen:
            found.update(tree.descendants(scope_id, parent_of))
        return found

    def entries(
        self, chosen: list[int] | None, base: str, descendants: bool = True
    ) -> list[CalendarEntry]:
        ids = self._scope_ids(chosen, descendants)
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
                    f"{base}/todos/{todo.item_id}",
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
                    f"{base}/deadlines#deadline-{d.fact_id}",
                    d.lead_days,
                )
            )
        return sorted(found, key=lambda e: (e.day, e.summary, e.uid))

    def render(self, chosen: list[int] | None, base: str, descendants: bool = True) -> bytes:
        return self.sink.render(
            self.entries(chosen, base, descendants), NAME, self.instance.clock()
        )
