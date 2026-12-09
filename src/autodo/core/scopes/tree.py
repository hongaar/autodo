"""The scope tree: names, cycles and paths (SCP-001, SCP-002). No code reads a name (P11)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from autodo.ports.scopes import Scope

NAME_MAX = 80
CHARTER_MAX = 8000


class ScopeRejected(Exception):
    """A change to the tree that may not be made. The message is user-facing."""


def check_name(name: str, scopes: Sequence[Scope], except_id: int | None = None) -> str:
    """A valid, unused scope name (SCP-001.c)."""
    name = " ".join(name.split())
    if not name:
        raise ScopeRejected("an area needs a name")
    if len(name) > NAME_MAX:
        raise ScopeRejected(f"an area name has at most {NAME_MAX} characters")
    for other in scopes:
        if other.id != except_id and other.name.casefold() == name.casefold():
            raise ScopeRejected(f"an area named {other.name} already exists")
    return name


def check_charter(text: str) -> str:
    text = text.replace("\r\n", "\n").strip()
    if len(text) > CHARTER_MAX:
        raise ScopeRejected(f"a charter has at most {CHARTER_MAX} characters")
    return text


def parents(scopes: Sequence[Scope]) -> dict[int, int | None]:
    return {s.id: s.parent_id for s in scopes}


def path(scope_id: int, parent_of: Mapping[int, int | None]) -> list[int]:
    """The ids from the root of the branch down to ``scope_id``."""
    ids: list[int] = []
    current: int | None = scope_id
    while current is not None and current not in ids:
        ids.append(current)
        current = parent_of.get(current)
    return list(reversed(ids))


def descendants(scope_id: int, parent_of: Mapping[int, int | None]) -> list[int]:
    """``scope_id`` and every scope under it, in tree order."""
    children: dict[int | None, list[int]] = {}
    for child, parent in sorted(parent_of.items()):
        children.setdefault(parent, []).append(child)
    found: list[int] = []
    todo = [scope_id]
    while todo:
        current = todo.pop(0)
        found.append(current)
        todo[0:0] = children.get(current, [])
    return found


def check_move(scope_id: int, parent_id: int | None, parent_of: Mapping[int, int | None]) -> None:
    """Refuse moving a scope under itself or one of its descendants (SCP-001.b)."""
    if parent_id is None:
        return
    if parent_id not in parent_of:
        raise ScopeRejected("there is no such parent area")
    if parent_id in descendants(scope_id, parent_of):
        raise ScopeRejected("an area cannot move under itself or one of the areas inside it")


def tree_order(scopes: Sequence[Scope]) -> list[tuple[Scope, int]]:
    """Every scope with its depth, parents before children, siblings by name."""
    by_parent: dict[int | None, list[Scope]] = {}
    for s in sorted(scopes, key=lambda s: s.name.casefold()):
        by_parent.setdefault(s.parent_id, []).append(s)
    out: list[tuple[Scope, int]] = []

    def walk(parent: int | None, depth: int) -> None:
        for s in by_parent.get(parent, []):
            out.append((s, depth))
            walk(s.id, depth + 1)

    walk(None, 0)
    return out
