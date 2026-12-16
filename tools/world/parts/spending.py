"""Where the world's money went (finance/categorisation, finance/budgeting): each payment of the
world in its category, as you put it, and the monthly limits you set."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from tools.world.parts import made

if TYPE_CHECKING:
    from autodo.instance import Instance


def seed(instance: Instance, world: dict[str, Any]) -> None:
    login = world["user"]["login"]
    payments = made(world, "money")
    service = instance.categories
    by_key = {c.key: c.id for c in service.categories()}
    for p in world["payments"]:
        if p.get("category"):
            service.set(login, payments[p["id"]], by_key[p["category"]])
    areas = {a.name: a.id for a in instance.scopes.areas()}
    area_of = {a["key"]: areas[a["name"]] for a in world["areas"]}
    for limit in world.get("limits", []):
        service.set_limit(
            login, area_of[limit["area"]], by_key[limit["category"]], limit["amount"], "EUR"
        )
