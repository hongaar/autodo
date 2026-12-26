"""What an instance keeps in ``/state`` outside the vault (design D1).

- ``instance.json``: the instance id, LAN access, certificate host names and the storage backend.
  Written atomically, and only by the UI (CFG-013, STO-004).
- ``update.json``: whether an update is wanted, for the host's task (CTR-011).
- ``lockout.json``: failed setup, login and recovery attempts per key (USR-004.c, VLT-005.b).
"""

from __future__ import annotations

import json
import os
import secrets
import threading
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import datetime
from pathlib import Path
from typing import cast

from autodo.core.auth import locked_until, recent_failures
from autodo.ports.storage import PAPERS

INSTANCE_FILE = "instance.json"
LOCKOUT_FILE = "lockout.json"
UPDATE_FILE = "update.json"
DEFAULT_STORAGE = "storage"
STAGING = "staging"


def write_atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{secrets.token_hex(4)}.tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        tmp.replace(path)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


@dataclass(frozen=True)
class StatePaths:
    root: Path

    @property
    def instance_file(self) -> Path:
        return self.root / INSTANCE_FILE

    @property
    def lockout_file(self) -> Path:
        return self.root / LOCKOUT_FILE

    @property
    def update_file(self) -> Path:
        return self.root / UPDATE_FILE

    @property
    def tls(self) -> Path:
        return self.root / "tls"

    @property
    def db(self) -> Path:
        return self.root / "db" / "autodo.db"

    @property
    def staging(self) -> Path:
        return self.root / STAGING

    @property
    def locks(self) -> Path:
        return self.root / "locks"

    @property
    def default_storage(self) -> Path:
        return self.root / DEFAULT_STORAGE


@dataclass(frozen=True)
class StorageSettings:
    driver: str
    path: Path


PAPERS_FOLDER = PAPERS
"""The papers folder's name until a user picks another (STO-017)."""


@dataclass(frozen=True)
class CloudSettings:
    """The connected cloud storage driver and the account to show (STO-004). Not secret."""

    driver: str
    account: str
    papers: str = PAPERS_FOLDER
    """The path of its papers folder from the top of the service (STO-017, STO-022)."""
    backup: str = ""
    """The path of its vault folder from the top of the service; empty means the driver's
    default (STO-023)."""


@dataclass(frozen=True)
class InstanceSettings:
    instance_id: str
    storage: StorageSettings
    lan: bool = False
    tailnet: bool = False
    """Open on the household's tailnet through autodo's own Tailscale (WEB-006)."""
    hostnames: tuple[str, ...] = field(default_factory=tuple[str, ...])
    cloud: CloudSettings | None = None
    """The service the backup goes to, one of ``drives``, or none (STO-018, STO-019)."""
    drives: tuple[CloudSettings, ...] = field(default_factory=tuple[CloudSettings, ...])
    """Every connected cloud storage service, one per driver (STO-019)."""
    language: str = "en"
    """The instance language, ``en`` or ``nl`` (LNG-001); settings without one mean English."""
    written_by_version: str | None = None
    """The version of the last image that started on this state (REL-007). Readable while the
    vault is locked, so a start can refuse state from a newer version before touching it."""

    def to_bytes(self) -> bytes:
        body: dict[str, object] = {
            "instance_id": self.instance_id,
            "storage": {"driver": self.storage.driver, "path": str(self.storage.path)},
            "lan": self.lan,
            "tailnet": self.tailnet,
            "hostnames": list(self.hostnames),
            "language": self.language,
        }
        if self.cloud is not None:
            body["cloud"] = {"driver": self.cloud.driver, "account": self.cloud.account}
        if self.drives:
            body["drives"] = [
                {"driver": d.driver, "account": d.account, "papers": d.papers, "backup": d.backup}
                for d in self.drives
            ]
        if self.written_by_version is not None:
            body["written_by_version"] = self.written_by_version
        return (json.dumps(body, indent=2, sort_keys=True) + "\n").encode()

    @classmethod
    def from_bytes(cls, data: bytes) -> InstanceSettings:
        body = cast(dict[str, object], json.loads(data))
        storage = cast(dict[str, object], body["storage"])
        cloud = cast(dict[str, object] | None, body.get("cloud"))
        drives = cast(list[dict[str, object]], body.get("drives") or ([cloud] if cloud else []))
        return cls(
            instance_id=str(body["instance_id"]),
            storage=StorageSettings(str(storage["driver"]), Path(str(storage["path"]))),
            lan=bool(body.get("lan", False)),
            tailnet=bool(body.get("tailnet", False)),
            hostnames=tuple(str(h) for h in cast(list[object], body.get("hostnames", []))),
            cloud=(
                CloudSettings(str(cloud["driver"]), str(cloud.get("account", "")))
                if cloud
                else None
            ),
            drives=tuple(
                CloudSettings(
                    str(d["driver"]),
                    str(d.get("account", "")),
                    str(d.get("papers") or PAPERS_FOLDER),
                    str(d.get("backup") or ""),
                )
                for d in drives
            ),
            language=str(body.get("language") or "en"),
            written_by_version=(
                str(body["written_by_version"]) if body.get("written_by_version") else None
            ),
        )

    def with_web(self, lan: bool, hostnames: tuple[str, ...]) -> InstanceSettings:
        return replace(self, lan=lan, hostnames=hostnames)


def load_settings(paths: StatePaths) -> InstanceSettings | None:
    try:
        return InstanceSettings.from_bytes(paths.instance_file.read_bytes())
    except FileNotFoundError:
        return None


def save_settings(paths: StatePaths, settings: InstanceSettings) -> None:
    write_atomic(paths.instance_file, settings.to_bytes())


class Lockout:
    """Failed attempts per key, kept in ``/state`` so a restart doesn't reset them."""

    def __init__(self, path: Path, clock: Callable[[], datetime]) -> None:
        self.path = path
        self.clock = clock
        self._lock = threading.Lock()

    def _load(self) -> dict[str, list[str]]:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        if not isinstance(data, dict):
            return {}
        return {
            str(k): [str(t) for t in cast(list[object], v)]
            for k, v in cast(dict[str, object], data).items()
            if isinstance(v, list)
        }

    def _failures(self, data: dict[str, list[str]], key: str) -> list[datetime]:
        return recent_failures([datetime.fromisoformat(t) for t in data.get(key, [])], self.clock())

    def locked(self, key: str) -> bool:
        with self._lock:
            return locked_until(self._failures(self._load(), key), self.clock()) is not None

    def fail(self, key: str) -> None:
        with self._lock:
            data = self._load()
            failures = [*self._failures(data, key), self.clock()]
            data[key] = [t.isoformat() for t in failures]
            write_atomic(self.path, json.dumps(data).encode())
