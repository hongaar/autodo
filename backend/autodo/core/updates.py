"""How an instance can be updated from the web interface (REL-024 to REL-026): rules only.

The app only ever says that an update is wanted. Which version comes, and how, is up to the launcher
or the task on the host (constitution P1, P14).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal

from autodo.core.release import Version, parse_or_none

Way = Literal["link", "tonight", "steps"]
"""``link``: the launcher's link on this computer; ``tonight``: a task on the host that looks once a
day; ``steps``: neither, so the user gets the steps."""

TASK_SEEN = timedelta(hours=48)
"""A nightly task may miss one night before ``Update tonight`` is no longer offered (REL-026.c)."""
LINK_HOST = "localhost"
"""The host name the launcher opens the app at; only there are browser and launcher together."""


@dataclass(frozen=True)
class Note:
    """What the app and the host's task leave for each other, readable while locked (CTR-011)."""

    wanted: str | None = None
    """The version that was available when a user asked for an update."""
    asked_at: datetime | None = None
    """When a task last asked."""
    went_back: str | None = None
    """The version that did not start, so the task went back."""


def is_wanted(note: Note, running: str) -> bool:
    """Whether an update still is wanted: no longer once that version runs (REL-026)."""
    wanted, now = parse_or_none(note.wanted), parse_or_none(running)
    return wanted is not None and (now is None or now < wanted)


def way(note: Note, link: bool, host: str, now: datetime) -> Way:
    if link and host == LINK_HOST:
        return "link"
    if note.asked_at is not None and now - note.asked_at <= TASK_SEEN:
        return "tonight"
    return "steps"


def did_not_start(note: Note, available: Version) -> bool:
    """Whether the available version is one the task already tried; the tag it follows may have been
    ahead of the last release check."""
    tried = parse_or_none(note.went_back)
    return tried is not None and not tried < available


__all__ = ["LINK_HOST", "Note", "Way", "did_not_start", "is_wanted", "way"]
