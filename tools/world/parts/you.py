"""What the world's user is called, in the settings store (CFG-023)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from autodo.instance import Instance


def seed(instance: Instance, world: dict[str, Any]) -> None:
    user = world["user"]
    instance.setting_store.set(user["login"], "you.name", user["name"])
