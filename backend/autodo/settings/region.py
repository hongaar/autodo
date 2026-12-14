"""Regional settings: the language (LNG-001) and time format (LNG-012), for everyone here."""

from __future__ import annotations

from dataclasses import replace

from autodo.core.settings import Definition, Kind
from autodo.settings import Entry
from autodo.settings.backings import InFile, Stored

GROUP = "Regional settings"
LANGUAGES = ("en", "nl")
TIME_FORMATS = ("24h", "12h")
LANGUAGE_SETTING = "region.language"
TIME_FORMAT_SETTING = "region.time_format"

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
]
