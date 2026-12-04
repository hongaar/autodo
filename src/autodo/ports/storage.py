"""The storage backend port (spec platform/storage-backends, design D5).

A small object store: whole objects addressed by a relative name. Every driver passes the shared
contract suite in ``tests/contract/storage_contract.py``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

_PART = re.compile(r"^[a-z0-9_.-]+$")


class StorageError(Exception):
    """The backend failed. The message is safe to show."""


class ObjectMissing(StorageError):
    def __init__(self, name: str) -> None:
        self.name = name
        super().__init__(f"no object named {name!r}")


class InvalidName(StorageError):
    def __init__(self, name: str) -> None:
        self.name = name
        super().__init__(
            f"invalid object name {name!r}: use a relative path of lowercase letters, digits, "
            "'-', '_' and '.', with no empty, '.' or '..' part"
        )


def check_name(name: str) -> str:
    """Return ``name`` if it is a safe object name, else raise :class:`InvalidName` (STO-001.c)."""
    parts = name.split("/")
    if not name or any(not p or p in {".", ".."} or not _PART.match(p) for p in parts):
        raise InvalidName(name)
    return name


@dataclass(frozen=True, slots=True)
class Capabilities:
    atomic_rename: bool = False
    conditional_put: bool = False
    change_notifications: bool = False


@dataclass(frozen=True, slots=True)
class ObjectInfo:
    name: str
    size: int
    modified: datetime


class StorageBackend(Protocol):
    driver: str
    capabilities: Capabilities

    def describe(self) -> str:
        """A short, user-facing description, such as the folder."""
        ...

    def get(self, name: str) -> bytes: ...
    def put(self, name: str, data: bytes) -> None:
        """Store the whole object atomically: readers see the old or the new content."""
        ...

    def list(self, prefix: str = "") -> list[str]:
        """Names starting with ``prefix``, sorted."""
        ...

    def delete(self, name: str) -> None: ...
    def stat(self, name: str) -> ObjectInfo | None: ...
