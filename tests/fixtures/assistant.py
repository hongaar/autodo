"""Helpers for the assistant tests. Synthetic scopes, items and texts only."""

from __future__ import annotations

from typing import Any

from autodo.assistant import AssistantService, Requested
from autodo.ports.assistant import Action
from autodo.ports.scopes import Scope
from tests.fixtures.llm import Rig


def svc(rig: Rig) -> AssistantService:
    return rig.instance.assistant


def scope(rig: Rig, name: str = "Household", parent: int | None = None) -> Scope:
    return rig.instance.scopes.add_scope("alex", name, parent)


def item(rig: Rig, scope_id: int, title: str = "A synthetic letter") -> int:
    return rig.instance.scopes.add_item("user:alex", scope_id, "document", title, "user")


def level(rig: Rig, scope_id: int, tool: str, value: str) -> None:
    svc(rig).set_level("alex", scope_id, tool, value)


def tag(rig: Rig, scope_id: int, item_id: int, value: str = "urgent", **kw: Any) -> Requested:
    reason = kw.pop("reason", "The letter asks for a reply this week.")
    return svc(rig).request(
        "example.tag", scope_id, {"item_id": item_id, "tag": value}, reason, **kw
    )


def action(rig: Rig, action_id: int | None) -> Action:
    assert action_id is not None
    return svc(rig).action(action_id)


def setting(rig: Rig, key: str) -> str | None:
    with rig.instance.store.session() as session:
        return session.get_setting(key)
