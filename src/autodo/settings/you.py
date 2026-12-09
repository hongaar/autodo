"""You: what autodo calls the user, and the language it writes in."""

from __future__ import annotations

from dataclasses import replace

from autodo.core.settings import Definition, Kind, Scope
from autodo.settings import Entry
from autodo.settings.backings import InFile, Mine

LANGUAGES = ("en", "nl")

SETTINGS = [
    Entry(
        Definition(
            "you.name",
            Kind.TEXT,
            "you",
            "You",
            "What I call you",
            "Used in the report and in drafts.",
            scope=Scope.USER,
            low=1,
            high=64,
        ),
        Mine(),
        default=lambda ctx: ctx.user,
    ),
    Entry(
        Definition(
            "you.language",
            Kind.CHOICE,
            "en",
            "You",
            "Language",
            "The language I write in, for everyone on this computer.",
            options=LANGUAGES,
        ),
        InFile(lambda s: s.language, lambda s, v: replace(s, language=str(v))),
    ),
]
