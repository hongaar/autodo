"""The working database: users, audit log, settings and the instance (spec USR-006, design D4)."""

from __future__ import annotations

from contextlib import AbstractContextManager
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from autodo.ports.jobs import JobSession


@dataclass(frozen=True, slots=True)
class Attribution:
    """Who wrote something, on which instance, and when (USR-006)."""

    actor: str
    instance_id: str
    at: datetime


@dataclass(frozen=True, slots=True)
class UserRecord:
    name: str
    created_at: datetime
    created_by: str
    instance_id: str
    theme: str | None = None
    """``light``, ``dark`` or ``None`` to match the device (UIX-006)."""
    last_seen_version: str | None = None
    """The release whose What's new the user last saw; ``None`` from before REL-008."""
    area_id: int | None = None
    """The area in view in the new app, ``None`` for All areas (API-006)."""


@dataclass(frozen=True, slots=True)
class AuditEvent:
    id: int
    at: datetime
    actor: str
    instance_id: str
    instance_name: str
    kind: str
    summary: str
    subject: str | None


class NewerDatabase(Exception):
    """The database is at a migration revision this version doesn't know (REL-007.b)."""


class DuplicateUser(Exception):
    def __init__(self, name: str) -> None:
        self.name = name
        super().__init__(f"user {name!r} already exists")


class Session(JobSession, Protocol):
    """One unit of work on the database."""

    # instance (USR-008)
    def add_instance(self, instance_id: str, name: str, by: Attribution) -> None: ...
    def instance_name(self, instance_id: str) -> str | None: ...
    def rename_instance(self, instance_id: str, name: str, by: Attribution) -> None: ...

    # users (USR-001 to USR-003)
    def add_user(self, name: str, by: Attribution, version: str | None = None) -> UserRecord: ...
    def get_user(self, name: str) -> UserRecord | None: ...
    def list_users(self) -> list[UserRecord]: ...
    def remove_user(self, name: str) -> None: ...
    def set_theme(self, name: str, theme: str | None, by: Attribution) -> None: ...
    def set_user_area(self, name: str, area_id: int | None) -> None: ...
    def set_last_seen_version(self, name: str, version: str) -> None: ...

    # audit log (USR-007)
    def add_event(
        self, by: Attribution, kind: str, summary: str, subject: str | None = None
    ) -> None: ...
    def list_events(self, offset: int, limit: int, kind: str | None = None) -> list[AuditEvent]: ...
    def count_events(self) -> int: ...

    # shared settings
    def get_setting(self, key: str) -> str | None: ...
    def set_setting(self, key: str, value: str, by: Attribution) -> None: ...
    def delete_setting(self, key: str) -> None: ...

    # a user's own settings (SET-005)
    def get_user_setting(self, user: str, key: str) -> str | None: ...
    def set_user_setting(self, user: str, key: str, value: str, by: Attribution) -> None: ...
    def delete_user_setting(self, user: str, key: str) -> None: ...


class Store(Protocol):
    def session(self) -> AbstractContextManager[Session]: ...
