"""Area names and charters (SCP-013, SCP-003). No code reads a name (P11)."""

from __future__ import annotations

from collections.abc import Sequence

from autodo.ports.scopes import Scope

NAME_MAX = 80
CHARTER_MAX = 8000


class ScopeRejected(Exception):
    """A change to an area that may not be made. The message is user-facing."""


def check_name(name: str, scopes: Sequence[Scope], except_id: int | None = None) -> str:
    """A valid, unused scope name (SCP-013.b)."""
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
