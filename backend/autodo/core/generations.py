"""Generations in cloud storage: names, manifests, verification, retention and staleness.

Spec platform/storage-backends (STO-007 to STO-012), design D6 of change `storage-drivers-sync`.
Pure rules: no I/O and no provider-specific code (P6).

The cloud folder holds, for each instance, its encrypted database copies and their manifests:

    instances/<instance id>/generations/<seq>-<parent>.db.enc
    instances/<instance id>/generations/<seq>-<parent>.manifest.enc

``seq`` is ten digits; ``parent`` names the generation it follows (``<instance id>.<seq>``), or
``root``. A generation counts only once its manifest exists (STO-008).
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta

from autodo.ports.jobs import JOBS, JobHistory, JobRun, JobStatus

MANIFEST_VERSION = 3
"""Version 3 adds ``descends_from`` (change `cloud-sharing-lease`, design D2)."""
PUBLISHED = "published generation"
"""How the message of a ``sync`` run that made a backup starts (ACT-009.d)."""
SYNC_MAX_AGE = timedelta(hours=48)
VAULT_HEADER = "vault.json"
OBJECTS = "objects/"
INSTANCES = "instances/"
INBOX = "inbox/"
"""Reserved for the file inbox (step 9); sync never writes, lists or deletes under it."""
ROOT = "root"
DB_SUFFIX = ".db.enc"
MANIFEST_SUFFIX = ".manifest.enc"
_GENERATION = re.compile(
    r"^instances/(?P<instance>[0-9a-f]+)/generations/"
    r"(?P<seq>\d{10})-(?P<parent>root|[0-9a-f]+\.\d{10})(?P<kind>\.db\.enc|\.manifest\.enc)$"
)


def instance_prefix(instance_id: str) -> str:
    return f"{INSTANCES}{instance_id}/"


def instance_file(instance_id: str) -> str:
    return f"{instance_prefix(instance_id)}instance.json.enc"


def generations_prefix(instance_id: str) -> str:
    return f"{instance_prefix(instance_id)}generations/"


@dataclass(frozen=True, order=True)
class GenerationId:
    instance_id: str
    seq: int
    parent: str = ROOT

    @property
    def token(self) -> str:
        """How a child names this generation as its parent."""
        return f"{self.instance_id}.{self.seq:010d}"

    @property
    def stem(self) -> str:
        return f"{generations_prefix(self.instance_id)}{self.seq:010d}-{self.parent}"

    @property
    def database(self) -> str:
        return self.stem + DB_SUFFIX

    @property
    def manifest(self) -> str:
        return self.stem + MANIFEST_SUFFIX

    def names(self) -> tuple[str, str]:
        return self.database, self.manifest


def parse(name: str) -> tuple[GenerationId, str] | None:
    """The generation a cloud name belongs to and its kind (``db`` or ``manifest``), if any."""
    match = _GENERATION.match(name)
    if match is None:
        return None
    kind = "db" if match["kind"] == DB_SUFFIX else "manifest"
    return GenerationId(match["instance"], int(match["seq"]), match["parent"]), kind


def complete(names: Iterable[str]) -> list[GenerationId]:
    """Generations whose manifest and database copy both exist, oldest first (STO-008)."""
    found: dict[GenerationId, set[str]] = {}
    for name in names:
        parsed = parse(name)
        if parsed is not None:
            found.setdefault(parsed[0], set()).add(parsed[1])
    return sorted(g for g, kinds in found.items() if kinds == {"db", "manifest"})


def newest(names: Iterable[str], instance_id: str | None = None) -> GenerationId | None:
    done = [g for g in complete(names) if instance_id is None or g.instance_id == instance_id]
    return done[-1] if done else None


def next_generation(names: Iterable[str], instance_id: str) -> GenerationId:
    """The generation to publish next: one past the highest number used, partial ones included."""
    own = [p[0] for n in names if (p := parse(n)) is not None and p[0].instance_id == instance_id]
    parent = newest(names, instance_id)
    seq = max((g.seq for g in own), default=0) + 1
    return GenerationId(instance_id, seq, parent.token if parent else ROOT)


# ── manifests (STO-010) ─────────────────────────────────────────────────────
@dataclass(frozen=True)
class Manifest:
    id: str
    """The generation's stem, e.g. ``instances/<id>/generations/0000000003-root``."""
    created_at: datetime
    app_version: str
    instance_id: str
    vault_id: str
    database_sha256: str
    """The sha256 of the encrypted database copy as uploaded."""
    content_sha256: str
    """A digest of the database's rows, to tell whether anything changed (STO-008.b)."""
    row_counts: dict[str, int]
    objects: dict[str, str]
    """Storage object names mapped to the sha256 of their decrypted content."""
    version: int = MANIFEST_VERSION
    descends_from: dict[str, int] = field(default_factory=dict[str, int])
    """Per instance, the newest of its generations this one contains, itself included (SHR-007,
    design D2). Empty means only itself, as a version 2 manifest is read."""

    @property
    def seq(self) -> int:
        parsed = parse(self.id + MANIFEST_SUFFIX)
        return 0 if parsed is None else parsed[0].seq

    @property
    def vector(self) -> dict[str, int]:
        """``descends_from`` with this generation's own entry always present."""
        found = dict(self.descends_from)
        found[self.instance_id] = max(found.get(self.instance_id, 0), self.seq)
        return found

    def to_json(self) -> str:
        return json.dumps(
            {
                "version": self.version,
                "id": self.id,
                "created_at": self.created_at.isoformat(),
                "app_version": self.app_version,
                "instance_id": self.instance_id,
                "vault_id": self.vault_id,
                "database_sha256": self.database_sha256,
                "content_sha256": self.content_sha256,
                "row_counts": self.row_counts,
                "objects": self.objects,
                "descends_from": self.descends_from,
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
            database_sha256=str(data["database_sha256"]),
            content_sha256=str(data["content_sha256"]),
            row_counts={str(k): int(v) for k, v in data["row_counts"].items()},
            objects={str(k): str(v) for k, v in data["objects"].items()},
            version=int(data["version"]),
            descends_from={str(k): int(v) for k, v in data.get("descends_from", {}).items()},
        )


@dataclass(frozen=True)
class Observed:
    """What a downloaded generation actually contains."""

    integrity: str
    """The database's integrity check with the vault key (``ok`` when healthy)."""
    database_sha256: str | None
    row_counts: dict[str, int]
    objects: dict[str, str | None] = field(default_factory=dict[str, "str | None"])
    """Object names from the manifest mapped to the sha256 of their decrypted content, or
    ``None`` when missing or not decryptable."""


def compare(manifest: Manifest, observed: Observed) -> list[str]:
    """Every difference between a manifest and a download, one readable line each (STO-010.b)."""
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
            problems.append(f"table {table}: manifest has {expected} rows, copy has {actual}")
    for name, expected_sha in sorted(manifest.objects.items()):
        actual_sha = observed.objects.get(name)
        if actual_sha is None:
            problems.append(f"object {name} is missing or does not decrypt")
        elif actual_sha != expected_sha:
            problems.append(f"object {name} does not match its sha256")
    return problems


# ── retention (STO-009) ─────────────────────────────────────────────────────
@dataclass(frozen=True)
class Cleanup:
    generations: tuple[str, ...]
    objects: tuple[str, ...]


def cleanup(
    cloud_names: Iterable[str],
    instance_id: str,
    kept: Manifest,
    kept_id: GenerationId,
    local_objects: Iterable[str],
    also_listed: Iterable[str] = (),
) -> Cleanup:
    """What to delete once ``kept_id`` is complete: this instance's other generations (complete
    or partial), then every object that neither ``kept`` lists, nor ``also_listed`` (other
    instances' newest generations and set-aside branches, STO-009.b), nor the local store holds.
    Nothing under another instance's folder is ever listed for deletion (P15)."""
    names = list(cloud_names)
    old = sorted(
        name
        for name in names
        if (p := parse(name)) is not None and p[0].instance_id == instance_id and p[0] != kept_id
    )
    keep_objects = set(kept.objects) | set(local_objects) | set(also_listed)
    unlisted = sorted(n for n in names if n.startswith(OBJECTS) and n not in keep_objects)
    return Cleanup(tuple(old), tuple(unlisted))


# ── staleness (STO-012, JOB-004) ────────────────────────────────────────────
@dataclass(frozen=True)
class Warning:
    kind: str
    """``cloud`` (none connected), ``sync`` or ``job``."""
    text: str
    job: str = ""
    """The failed job's name, for ``job`` warnings."""
    message: str = ""
    """The failed run's message, for ``job`` warnings."""
    also: tuple[str, ...] = ()
    """Other jobs whose latest run failed with the same message (JOB-006)."""


NO_CLOUD = (
    "Your data exists only on this computer. Connect cloud storage so that losing this computer "
    "or its autodo volume doesn't lose it."
)


def _when(at: datetime) -> str:
    return at.astimezone(UTC).strftime("%Y-%m-%d %H:%M UTC")


def _finished(run: JobRun) -> datetime:
    return run.finished_at or run.started_at


def _failed(histories: Mapping[str, JobHistory]) -> list[tuple[str, JobRun]]:
    """The current jobs whose latest run failed, ``sync`` first, then by name."""
    found = [
        (job, run)
        for job, history in sorted(histories.items())
        if job in JOBS and (run := history.latest) is not None and run.status is JobStatus.FAILED
    ]
    return sorted(found, key=lambda pair: pair[0] != "sync")


def warnings(histories: Mapping[str, JobHistory], now: datetime, connected: bool) -> list[Warning]:
    """Dashboard warnings: no cloud storage, a stale sync, failed jobs. Each problem once: a
    failed sync stands for the stale sync it causes, and jobs that failed with the same message
    are one warning naming the others (JOB-006)."""
    result: list[Warning] = []
    failed = _failed(histories)
    sync_failed = any(job == "sync" for job, _ in failed)
    if not connected:
        result.append(Warning("cloud", NO_CLOUD))
    elif not sync_failed:
        synced = histories.get("sync", JobHistory(None, None)).last_success
        if synced is None:
            result.append(Warning("sync", "Nothing has been synced to cloud storage yet."))
        elif now - _finished(synced) > SYNC_MAX_AGE:
            hours = int((now - _finished(synced)).total_seconds() // 3600)
            result.append(
                Warning(
                    "sync",
                    f"The last successful sync to cloud storage was at "
                    f"{_when(_finished(synced))}, {hours} hours ago.",
                )
            )
    shown: dict[str, int] = {}
    for job, run in failed:
        key = run.message.strip()
        if key and key in shown:
            first = result[shown[key]]
            result[shown[key]] = replace(first, also=(*first.also, job))
            continue
        shown[key] = len(result)
        result.append(
            Warning(
                "job",
                f"Job {job} failed at {_when(_finished(run))}: {run.message}",
                job,
                run.message,
            )
        )
    return result
