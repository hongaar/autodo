"""Which views went stale, for the app's event stream (API-008, API-009).

Services announce the topics a change touches; each open stream listens for them. A notice holds
topic names only, never data: the app fetches the views again through the normal API.
Announcing is thread-safe and never blocks, so jobs and request handlers call it from any thread.
"""

from __future__ import annotations

import asyncio
import contextlib
import threading
from collections.abc import Iterable

TODAY = "today"
MAIL = "mail"
PAPERS = "papers"
MONEY = "money"
OFFICE = "office"
CALENDAR = "calendar"
SETTINGS = "settings"
SHELL = "shell"
TOPICS = (TODAY, MAIL, PAPERS, MONEY, OFFICE, CALENDAR, SETTINGS, SHELL)
"""Every topic, in a stable order."""

GATHER_S = 0.25
"""Notices that come this close together reach a stream as one event."""


class Listener:
    """One open stream: the topics announced since it last looked, for its tab and session."""

    def __init__(self, tab: str, session: str, loop: asyncio.AbstractEventLoop) -> None:
        self.tab = tab
        self.session = session
        self._loop = loop
        self._woken = asyncio.Event()
        self._pending: set[str] = set()
        self._lock = threading.Lock()
        self.ended = False

    def _wake(self) -> None:
        with contextlib.suppress(RuntimeError):  # the stream's loop is gone
            self._loop.call_soon_threadsafe(self._woken.set)

    def put(self, topics: Iterable[str]) -> None:
        with self._lock:
            self._pending.update(topics)
        self._wake()

    def end(self) -> None:
        self.ended = True
        self._wake()

    async def next(self, wait_s: float, gather_s: float = GATHER_S) -> list[str] | None:
        """The topics announced next, in a stable order; ``None`` when ``wait_s`` passed without
        any, or the listener ended with none pending."""
        try:
            await asyncio.wait_for(self._woken.wait(), wait_s)
        except TimeoutError:
            return None
        if not self.ended and gather_s:
            await asyncio.sleep(gather_s)
        self._woken.clear()
        with self._lock:
            found, self._pending = self._pending, set()
        return [t for t in TOPICS if t in found] or None


class Notices:
    """The instance's notice board."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._listeners: list[Listener] = []

    def listen(self, tab: str, session: str) -> Listener:
        listener = Listener(tab, session, asyncio.get_running_loop())
        with self._lock:
            self._listeners.append(listener)
        return listener

    def leave(self, listener: Listener) -> None:
        with self._lock:
            if listener in self._listeners:
                self._listeners.remove(listener)

    def listening(self) -> int:
        with self._lock:
            return len(self._listeners)

    def announce(self, topics: Iterable[str], tab: str | None = None) -> None:
        """Tell every stream that ``topics`` went stale, except the tab ``tab`` that made it."""
        wanted = [t for t in topics if t in TOPICS]
        if not wanted:
            return
        with self._lock:
            listeners = list(self._listeners)
        for listener in listeners:
            if tab is None or listener.tab != tab:
                listener.put(wanted)

    def end_session(self, session: str) -> None:
        """End the streams of a session that logged out (API-008.d)."""
        with self._lock:
            listeners = [lsn for lsn in self._listeners if lsn.session == session]
        for listener in listeners:
            listener.end()

    def end_all(self) -> None:
        """End every stream: the vault locked or the instance stops."""
        with self._lock:
            listeners = list(self._listeners)
        for listener in listeners:
            listener.end()


_JOB_TOPICS: dict[str, tuple[str, ...]] = {
    "mail-sweep": (MAIL,),
    "inbox-sweep": (PAPERS,),
    "fx-rates-fetch": (MONEY,),
    "bank-fetch": (MONEY,),
    "deadlines": (CALENDAR,),
    "memory-update": (),
}
_QUIET_JOBS = frozenset({"paper-copy", "search-embed", "search-reindex", "release-check"})
"""Upkeep that changes no view but the job list; it runs often, so it does not stir Today."""


def job_topics(job: str) -> tuple[str, ...]:
    """What a finished run of ``job`` makes stale (API-009.b): its own screen, Today and the job
    list in the Back office; upkeep jobs only the job list."""
    if job in _QUIET_JOBS:
        return (OFFICE,)
    return (TODAY, *_JOB_TOPICS.get(job, ()), OFFICE)


_WRITE_TOPICS: dict[str, tuple[str, ...]] = {
    "today": (TODAY,),
    "receipt": (TODAY, MONEY),
    "mail": (TODAY, MAIL),
    "papers": (TODAY, PAPERS),
    "money": (TODAY, MONEY),
    "calendar": (TODAY, CALENDAR),
    "settings": (SETTINGS, OFFICE, SHELL),
    "shell": TOPICS,
    "areas": TOPICS,
    "profile": (OFFICE, SHELL),
    "know": (OFFICE, TODAY),
    "may": (OFFICE, TODAY),
    "did": (OFFICE, TODAY),
    "connections": (OFFICE, TODAY),
    "installation": (OFFICE, TODAY),
    "sharing": (OFFICE, TODAY),
}
"""What a change through the API makes stale, by the first part of its path (API-009.c). Logging in
and asking in Find change no view."""


def write_topics(path: str) -> tuple[str, ...]:
    """The topics a successful change at ``/api/<path>`` touches."""
    first = path.removeprefix("/api/").strip("/").split("/", 1)[0]
    return _WRITE_TOPICS.get(first, ())
