"""Papers: the area a file in the inbox goes to when nothing else says (INB), and how often a
backup is made (STO-027)."""

from __future__ import annotations

from autodo.core.scheduler import BACKUP_DEFAULT, BACKUP_MAX, BACKUP_MIN, BACKUP_SETTING
from autodo.core.settings import Definition, Kind, Value
from autodo.inbox import DEFAULT_SCOPE
from autodo.settings import Ctx, Entry
from autodo.settings.backings import Custom, Stored


def _get(definition: Definition, ctx: Ctx) -> Value:
    raw = ctx.session.get_setting(DEFAULT_SCOPE)
    if raw is None or not raw.isdigit():
        return None
    return ctx.area_keys().get(int(raw))


def _put(definition: Definition, ctx: Ctx, value: Value) -> None:
    if value is None:
        ctx.session.delete_setting(DEFAULT_SCOPE)
        return
    found = next(a for a, key in ctx.area_keys().items() if key == value)
    ctx.session.set_setting(DEFAULT_SCOPE, str(found), ctx.at)


SETTINGS = [
    Entry(
        Definition(
            "papers.inbox_area",
            Kind.CHOICE,
            None,
            "Papers",
            "Area for files in the inbox",
            "Where a file goes when I cannot tell its area.",
            optional=True,
        ),
        Custom(_get, _put),
        options=lambda ctx: tuple(ctx.area_keys().values()),
    ),
    Entry(
        Definition(
            BACKUP_SETTING,
            Kind.NUMBER,
            BACKUP_DEFAULT,
            "Papers",
            "How often I make a backup",
            "I upload a copy only when something changed since the last one.",
            low=BACKUP_MIN,
            high=BACKUP_MAX,
            unit="minutes",
        ),
        Stored(),
    ),
]
