"""The areas of the world, in its order, so they get its paper stocks (SCP-010).

The first is the default area that setup made (SCP-011), renamed to the world's name if needed.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from autodo.instance import Instance


def seed(instance: Instance, world: dict[str, Any]) -> None:
    login = world["user"]["login"]
    scopes = instance.scopes
    for n, area in enumerate(world["areas"]):
        if n == 0:
            made = scopes.default_area()
            scopes.rename_scope(login, made.id, area["name"])
        else:
            made = scopes.add_scope(login, area["name"])
        if made.stock != area["stock"]:
            instance.scopes.set_stock(login, made.id, area["stock"])
