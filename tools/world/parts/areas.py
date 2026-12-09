"""The areas of the world, in its order, so they get its paper stocks (SCP-010)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from autodo.instance import Instance


def seed(instance: Instance, world: dict[str, Any]) -> None:
    login = world["user"]["login"]
    for area in world["areas"]:
        made = instance.scopes.add_scope(login, area["name"], None)
        if made.stock != area["stock"]:
            instance.scopes.set_stock(login, made.id, area["stock"])
