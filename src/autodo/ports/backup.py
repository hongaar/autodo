"""The backup target port (spec platform/backup-restore)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Protocol


class BackupError(Exception):
    """A backup tool failed. The message is safe to show (secrets redacted)."""


class RepositoryMissing(BackupError):
    pass


@dataclass(frozen=True, slots=True)
class Snapshot:
    id: str
    time: datetime
    paths: tuple[str, ...]
    tags: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class RetentionPolicy:
    daily: int = 7
    weekly: int = 5
    monthly: int = 12
    yearly: int = 8


class BackupTarget(Protocol):
    def exists(self) -> bool: ...
    def init(self) -> None: ...
    def backup(
        self,
        paths: list[Path],
        excludes: list[str],
        tags: list[str],
        time: datetime | None = None,
    ) -> str:
        """Create a snapshot and return its id."""
        ...

    def forget(self, policy: RetentionPolicy, tag: str) -> None: ...
    def check(self, read_data_subset: str | None = None, read_all: bool = False) -> None: ...
    def snapshots(self, tag: str | None = None) -> list[Snapshot]: ...
    def restore(self, snapshot_id: str, target: Path) -> None: ...
    def list_files(self, snapshot_id: str) -> list[str]: ...
