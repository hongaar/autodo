"""Look: night shift, text size and motion, each user their own (UIX-006)."""

from __future__ import annotations

from autodo.core.settings import Definition, Kind, Scope, Value
from autodo.settings import Ctx, Entry
from autodo.settings.backings import Custom, Mine

NIGHT = {"always": "dark", "never": "light"}
"""Night shift as the user's theme; ``follow_device`` is no theme of their own."""


def _get_night(definition: Definition, ctx: Ctx) -> Value:
    user = ctx.session.get_user(ctx.user)
    theme = None if user is None else user.theme
    return next((k for k, v in NIGHT.items() if v == theme), None)


def _put_night(definition: Definition, ctx: Ctx, value: Value) -> None:
    ctx.session.set_theme(ctx.user, NIGHT.get(str(value)), ctx.at)


SETTINGS = [
    Entry(
        Definition(
            "look.night_shift",
            Kind.CHOICE,
            "follow_device",
            "Look",
            "Night shift",
            "The dark version of the page.",
            scope=Scope.USER,
            options=("follow_device", "always", "never"),
        ),
        Custom(_get_night, _put_night),
    ),
    Entry(
        Definition(
            "look.text_size",
            Kind.CHOICE,
            "normal",
            "Look",
            "Text size",
            "Large makes everything a step bigger.",
            scope=Scope.USER,
            options=("normal", "large"),
        ),
        Mine(),
    ),
    Entry(
        Definition(
            "look.motion",
            Kind.SWITCH,
            True,
            "Look",
            "Things move when they change",
            "Off keeps the page still.",
            scope=Scope.USER,
        ),
        Mine(),
    ),
]
