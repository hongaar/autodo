"""Regional settings: the language (LNG-001), time format (LNG-012) and time zone (EVT-010), for
everyone here."""

from __future__ import annotations

import os
from dataclasses import replace
from typing import TYPE_CHECKING
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from autodo.core.settings import Definition, Invalid, Kind
from autodo.settings import Entry
from autodo.settings.backings import InFile, Stored

GROUP = "Regional settings"
LANGUAGES = ("en", "nl")
TIME_FORMATS = ("24h", "12h")
LANGUAGE_SETTING = "region.language"
TIME_FORMAT_SETTING = "region.time_format"
TIME_ZONE_SETTING = "region.time_zone"

if TYPE_CHECKING:
    from autodo.ports.store import Session


def _zone(text: str) -> str:
    """An IANA time zone name such as ``Europe/Amsterdam``."""
    name = text.strip()
    try:
        ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        raise Invalid from None
    return name


def computer_zone() -> str:
    """The container's ``TZ`` when it names a zone, else ``UTC`` (EVT-010)."""
    try:
        return _zone(os.environ.get("TZ", "").lstrip(":"))
    except Invalid:
        return "UTC"


def time_zone(session: Session) -> str:
    """The instance's time zone, ``region.time_zone`` (EVT-010)."""
    return session.get_setting(TIME_ZONE_SETTING) or computer_zone()


_TIME_ZONE = Definition(
    TIME_ZONE_SETTING,
    Kind.TEXT,
    "UTC",
    GROUP,
    "Time zone",
    "The zone of the times on the Calendar, such as Europe/Amsterdam.",
    low=1,
    high=64,
    check=_zone,
)

SETTINGS = [
    Entry(
        Definition(
            LANGUAGE_SETTING,
            Kind.CHOICE,
            "en",
            GROUP,
            "Language",
            "The screens, and what I write and ask the AI in, for everyone on this computer.",
            options=LANGUAGES,
        ),
        InFile(lambda s: s.language, lambda s, v: replace(s, language=str(v))),
    ),
    Entry(
        Definition(
            TIME_FORMAT_SETTING,
            Kind.CHOICE,
            "24h",
            GROUP,
            "Time format",
            "13:30 or 1:30 PM, on every screen.",
            options=TIME_FORMATS,
        ),
        Stored(),
    ),
    Entry(
        _TIME_ZONE,
        Stored(),
        default=lambda _ctx: computer_zone(),
    ),
]
