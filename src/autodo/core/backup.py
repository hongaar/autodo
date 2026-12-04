"""Backup manifests, restore verification and staleness rules (spec platform/backup-restore)."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from autodo.ports.jobs import JobHistory, JobRun, JobStatus

MANIFEST_VERSION = 1
BACKUP_MAX_AGE = timedelta(hours=48)
DRILL_MAX_AGE = timedelta(days=35)


def manifest_id(at: datetime) -> str:
    return at.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")


@dataclass(frozen=True)
class Manifest:
    id: str
    created_at: datetime
    app_version: str
    instance_id: str
    vault_id: str
    state_dir: str
    """The absolute path of ``/state`` on the instance that made the backup."""
    storage_dir: str
    """The absolute path of the storage backend folder that was backed up."""
    database_sha256: str
    row_counts: dict[str, int]
    objects: dict[str, str]
    """Storage object names mapped to the sha256 of their decrypted content."""
    version: int = MANIFEST_VERSION

    def to_json(self) -> str:
        return json.dumps(
            {
                "version": self.version,
                "id": self.id,
                "created_at": self.created_at.isoformat(),
                "app_version": self.app_version,
                "instance_id": self.instance_id,
                "vault_id": self.vault_id,
                "state_dir": self.state_dir,
                "storage_dir": self.storage_dir,
                "database_sha256": self.database_sha256,
                "row_counts": self.row_counts,
                "objects": self.objects,
            },
            indent=2,
            sort_keys=True,
        )

    @classmethod
    def from_json(cls, text: str) -> Manifest:
        data = json.loads(text)
        return cls(
            id=str(data["id"]),
            created_at=datetime.fromisoformat(data["created_at"]),
            app_version=str(data["app_version"]),
            instance_id=str(data["instance_id"]),
            vault_id=str(data["vault_id"]),
            state_dir=str(data["state_dir"]),
            storage_dir=str(data["storage_dir"]),
            database_sha256=str(data["database_sha256"]),
            row_counts={str(k): int(v) for k, v in data["row_counts"].items()},
            objects={str(k): str(v) for k, v in data["objects"].items()},
            version=int(data["version"]),
        )


@dataclass(frozen=True)
class Observed:
    """What a restored copy actually contains."""

    integrity: str
    """The database's integrity check with the vault key (``ok`` when healthy)."""
    database_sha256: str | None
    row_counts: dict[str, int]
    objects: dict[str, str | None] = field(default_factory=dict[str, "str | None"])
    """Object names from the manifest mapped to the sha256 of their decrypted content, or
    ``None`` when missing or not decryptable."""


def compare(manifest: Manifest, observed: Observed) -> list[str]:
    """Every difference between a manifest and a restore, one readable line each (BAK-005)."""
    problems: list[str] = []
    if observed.database_sha256 is None:
        problems.append("database copy is missing")
    else:
        if observed.integrity != "ok":
            problems.append(f"database integrity check failed: {observed.integrity}")
        if observed.database_sha256 != manifest.database_sha256:
            problems.append("database copy does not match the sha256 in the manifest")
    for table in sorted(set(manifest.row_counts) | set(observed.row_counts)):
        expected = manifest.row_counts.get(table)
        actual = observed.row_counts.get(table)
        if expected != actual:
            problems.append(f"table {table}: manifest has {expected} rows, restore has {actual}")
    for name, expected_sha in sorted(manifest.objects.items()):
        actual_sha = observed.objects.get(name)
        if actual_sha is None:
            problems.append(f"object {name} is missing or does not decrypt")
        elif actual_sha != expected_sha:
            problems.append(f"object {name} does not match its sha256")
    return problems


@dataclass(frozen=True)
class Warning:
    kind: str
    """``backup``, ``drill`` or ``job``."""
    text: str
    job: str = ""
    """The failed job's name, for ``job`` warnings."""


def _when(at: datetime) -> str:
    return at.astimezone(UTC).strftime("%Y-%m-%d %H:%M UTC")


def warnings(histories: Mapping[str, JobHistory], now: datetime) -> list[Warning]:
    """Dashboard warnings for stale backups and drills and failed jobs (BAK-007, JOB-004)."""
    result: list[Warning] = []
    backup = histories.get("backup", JobHistory(None, None)).last_success
    if backup is None:
        result.append(Warning("backup", "No backup has ever succeeded."))
    elif now - _finished(backup) > BACKUP_MAX_AGE:
        hours = int((now - _finished(backup)).total_seconds() // 3600)
        result.append(
            Warning(
                "backup",
                f"The last successful backup was at {_when(_finished(backup))}, {hours} hours ago.",
            )
        )
    drill = histories.get("drill", JobHistory(None, None)).last_success
    if drill is None or now - _finished(drill) > DRILL_MAX_AGE:
        when = "never" if drill is None else f"last on {_when(_finished(drill))}"
        result.append(Warning("drill", f"No restore drill succeeded in the last 35 days ({when})."))
    for job, history in sorted(histories.items()):
        latest = history.latest
        if latest is not None and latest.status is JobStatus.FAILED:
            result.append(
                Warning(
                    "job",
                    f"Job {job} failed at {_when(_finished(latest))}: {latest.message}",
                    job,
                )
            )
    return result


def _finished(run: JobRun) -> datetime:
    return run.finished_at or run.started_at
