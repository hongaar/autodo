"""Areas for tests: a fresh instance already has its default area, `Household` (SCP-011)."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from autodo.instance import Instance
    from autodo.ports.scopes import Scope


def area(instance: Instance, name: str, by: str = "alex") -> Scope:
    """The area called ``name``: the existing one, else a new one."""
    found = next((s for s in instance.scopes.scopes() if s.name == name), None)
    return found if found is not None else instance.scopes.add_scope(by, name)
