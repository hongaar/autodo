"""Areas: each area's paper (SCP-010), one setting per area, keyed by the area."""

from __future__ import annotations

from autodo.core.scopes.stocks import STOCKS
from autodo.core.settings import Definition, Kind, Scope, Value
from autodo.settings import Ctx, Entry
from autodo.settings.backings import Custom


def _get(definition: Definition, ctx: Ctx) -> Value:
    area = None if ctx.area is None else ctx.session.get_scope(ctx.area.id)
    return None if area is None else area.stock


def _put(definition: Definition, ctx: Ctx, value: Value) -> None:
    if ctx.area is not None:
        ctx.session.set_scope_stock(ctx.area.id, str(value or definition.default))


SETTINGS = [
    Entry(
        Definition(
            "areas.{area}.paper",
            Kind.CHOICE,
            STOCKS[0],
            "Areas",
            "Paper for {area}",
            "The colour of the page when you look at {area}.",
            scope=Scope.AREA,
            options=STOCKS,
        ),
        Custom(_get, _put),
    ),
]
