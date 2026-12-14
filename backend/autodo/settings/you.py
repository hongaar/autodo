"""You: what autodo calls the user."""

from __future__ import annotations

from autodo.core.settings import Definition, Kind, Scope
from autodo.settings import Entry
from autodo.settings.backings import Mine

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
]
