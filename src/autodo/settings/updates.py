"""Updates: the release check and its channel (REL-017, REL-021)."""

from __future__ import annotations

from autodo.core.release import CHANNELS
from autodo.core.settings import Definition, Kind, Value
from autodo.release_check import AVAILABLE, CHANGELOG, CHANNEL, RESULT_KEYS, STATE
from autodo.settings import Ctx, Entry
from autodo.settings.backings import Stored


def _forget(keys: tuple[str, ...]):
    def after(ctx: Ctx, value: Value) -> None:
        for key in keys:
            ctx.session.set_setting(key, "", ctx.at)

    return after


def _off_forgets(ctx: Ctx, value: Value) -> None:
    if value is not True:  # REL-020.c: forget what was found
        _forget(RESULT_KEYS)(ctx, value)


SETTINGS = [
    Entry(
        Definition(
            "updates.release_check",
            Kind.SWITCH,
            False,
            "Updates",
            "Look for new versions",
            "Once a day I ask autodo.now which version is the newest. Nothing else is sent.",
        ),
        Stored(STATE, after=_off_forgets),
    ),
    Entry(
        Definition(
            "updates.channel",
            Kind.CHOICE,
            CHANNELS[0],
            "Updates",
            "Which versions",
            "Stable, or next to try versions before they are stable.",
            options=CHANNELS,
        ),
        Stored(CHANNEL, after=_forget((AVAILABLE, CHANGELOG))),
    ),
]
