"""Backups, verification, drills and restore on the vault (spec platform/backup-restore, D7, D8).

The backup target is a folder set on the settings page. It holds the restic repository
(``restic/``) and a copy of the vault header (``vault-header.json``), so the recovery key alone
can open the backups on a new machine (BAK-008, BAK-009). restic's password is derived from the
vault and passed on standard input (BAK-003.b).
"""

from __future__ import annotations

import hashlib
import secrets
import shutil
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from cryptography.exceptions import InvalidTag

from autodo import __version__
from autodo.adapters.restic import ResticTarget
from autodo.adapters.sqlite.backup_copy import copy_database, integrity, row_counts, sha256_file
from autodo.adapters.state import (
    INSTANCE_FILE,
    InstanceSettings,
    StatePaths,
    StorageSettings,
    write_atomic,
)
from autodo.adapters.storage.local_dir import FolderRejected, LocalDir, check_folder
from autodo.core import objects
from autodo.core.backup import Manifest, Observed, compare, manifest_id
from autodo.core.jobs import JobFailed
from autodo.core.vault import HEADER_NAME, Header, Keys, VaultError, WrongSecret, unwrap
from autodo.ports.backup import BackupError, RetentionPolicy, Snapshot

if TYPE_CHECKING:
    from autodo.instance import Instance

TAG = "autodo"
TARGET_SETTING = "backup.target"
REPOSITORY = "restic"
HEADER_COPY = "vault-header.json"
CURRENT = "current"
DB_COPY = "autodo.db"
MANIFEST = "manifest.json"
NO_TARGET = "no backup target is set; set one on the settings page (Settings, Backups)"


class TargetRejected(Exception):
    """A backup target that may not be used. The message is user-facing (CFG-004.b, BAK-001.d)."""


class RestoreFailed(Exception):
    """A restore that could not be done. The message is user-facing (BAK-009.b, BAK-009.c)."""


def _inside(path: Path, folder: Path) -> bool:
    path, folder = path.resolve(), folder.resolve()
    return path == folder or path.is_relative_to(folder)


def _restored(scratch: Path, original: Path | str) -> Path:
    """Where restic put ``original`` when restoring into ``scratch``."""
    path = Path(original)
    return scratch / path.relative_to(path.anchor)


def verify_restore(scratch: Path, manifest: Manifest, keys: Keys) -> list[str]:
    """Compare a restored copy with its manifest, opening everything with ``keys`` (BAK-005)."""
    staging = _restored(scratch, manifest.state_dir) / "backup-staging" / CURRENT
    database = staging / DB_COPY
    storage = _restored(scratch, manifest.storage_dir)
    observed_objects: dict[str, str | None] = {}
    for name in manifest.objects:
        path = storage / name
        try:
            content = objects.decrypt(keys, name, path.read_bytes())
            observed_objects[name] = hashlib.sha256(content).hexdigest()
        except (OSError, InvalidTag):
            observed_objects[name] = None
    if database.is_file():
        check = integrity(database, keys.db)
        observed = Observed(
            integrity=check,
            database_sha256=sha256_file(database),
            row_counts=row_counts(database, keys.db) if check == "ok" else {},
            objects=observed_objects,
        )
    else:
        observed = Observed("missing", None, {}, observed_objects)
    return compare(manifest, observed)


def _manifest_in(scratch: Path, snapshot: Snapshot) -> Manifest:
    for path in snapshot.paths:
        if path.endswith(f"backup-staging/{CURRENT}"):
            candidate = _restored(scratch, path) / MANIFEST
            if candidate.is_file():
                return Manifest.from_json(candidate.read_text(encoding="utf-8"))
    raise JobFailed(f"snapshot {snapshot.id[:8]} has no manifest")


@dataclass(frozen=True)
class SnapshotLayout:
    """Where a snapshot's parts came from, read from its paths before restoring (BAK-009.c)."""

    state_dir: Path
    storage_dir: Path

    @classmethod
    def of(cls, snapshot: Snapshot) -> SnapshotLayout:
        state = next(
            (Path(p).parent for p in snapshot.paths if p.endswith(f"/{INSTANCE_FILE}")), None
        )
        if state is None:
            raise RestoreFailed("the latest backup has no instance settings; it is not usable")
        known = {
            str(state / INSTANCE_FILE),
            str(state / "tls"),
            str(state / "backup-staging" / CURRENT),
        }
        others = [Path(p) for p in snapshot.paths if p not in known]
        if len(others) != 1:
            raise RestoreFailed("the latest backup does not hold exactly one storage folder")
        return cls(state, others[0])

    @property
    def storage_in_state(self) -> bool:
        return self.storage_dir.is_relative_to(self.state_dir)


class BackupService:
    def __init__(self, instance: Instance, policy: RetentionPolicy | None = None) -> None:
        self.instance = instance
        self.policy = policy or RetentionPolicy()

    @property
    def paths(self) -> StatePaths:
        return self.instance.paths

    def restic(self, repository: Path, password: Callable[[], str] | None = None) -> ResticTarget:
        if password is None:
            keys = self.instance.keys
            password = lambda: keys.restic_password  # noqa: E731 - a deferred read
        return ResticTarget(repository, password, executable=self.instance.options.restic)

    # ── target (BAK-001, CFG-004) ───────────────────────────────────────────
    def target(self) -> Path | None:
        with self.instance.store.session() as session:
            value = session.get_setting(TARGET_SETTING)
        return None if value is None else Path(value)

    def suggested_target(self) -> Path | None:
        """The mounted ``/backup`` folder while no target is set (BAK-001.c)."""
        mount = self.instance.options.backup_mount
        return mount if mount is not None and self.target() is None else None

    def check_target(self, folder: Path) -> Path:
        try:
            check_folder(folder)
        except FolderRejected as exc:
            raise TargetRejected(str(exc)) from None
        storage = self.instance.settings.storage.path
        for inside, what in ((self.paths.root, "/state"), (storage, "the storage backend folder")):
            if _inside(folder, inside) or _inside(inside, folder):
                raise TargetRejected(f"{folder} overlaps {what}; choose a separate folder")
        return folder

    def set_target(self, by: str, text: str) -> str:
        folder = self.check_target(Path(text.strip()))
        repository = self.restic(folder / REPOSITORY)
        try:
            if repository.exists():
                if not repository.opens():
                    raise TargetRejected(
                        f"{folder} holds another instance's backups; choose another folder"
                    )
                message = f"found the backup repository at {folder / REPOSITORY}"
            else:
                folder.mkdir(mode=0o700, parents=True, exist_ok=True)
                repository.init()
                message = f"created an encrypted backup repository at {folder / REPOSITORY}"
        except BackupError as exc:
            raise TargetRejected(str(exc)) from None
        with self.instance.store.session() as session:
            changed = session.get_setting(TARGET_SETTING) != str(folder)
            attribution = self.instance.attribution(f"user:{by}")
            session.set_setting(TARGET_SETTING, str(folder), attribution)
            if changed:
                session.add_event(attribution, "setting", f"{by} set the backup target to {folder}")
        self.write_header_copy(self.instance.vault.header_bytes())
        return message

    def write_header_copy(self, header: bytes) -> None:
        """Keep ``vault-header.json`` at the target equal to the live header (BAK-008)."""
        target = self.target()
        if target is not None and target.is_dir():
            write_atomic(target / HEADER_COPY, header)

    def _repository(self) -> tuple[Path, ResticTarget]:
        target = self.target()
        if target is None:
            raise JobFailed(NO_TARGET)
        repository = self.restic(target / REPOSITORY)
        if not repository.exists():
            raise JobFailed(
                f"no backup repository at {target / REPOSITORY}; set the backup target again "
                "on the settings page"
            )
        return target, repository

    def work(self, job: str) -> Callable[[], str]:
        return {"backup": self.run, "backup-check": self.check, "drill": self.drill}[job]

    # ── backup (BAK-002, BAK-003, BAK-004) ──────────────────────────────────
    def _stage(self, staging: Path) -> Manifest:
        instance = self.instance
        keys = instance.keys
        if staging.exists():
            shutil.rmtree(staging)
        staging.mkdir(mode=0o700, parents=True)
        copy = staging / DB_COPY
        copy_database(self.paths.db, copy, keys.db)
        check = integrity(copy, keys.db)
        if check != "ok":
            raise JobFailed(f"the database copy failed its integrity check: {check}")
        now = instance.clock()
        manifest = Manifest(
            id=manifest_id(now),
            created_at=now,
            app_version=__version__,
            instance_id=instance.instance_id,
            vault_id=keys.vault_id,
            state_dir=str(self.paths.root),
            storage_dir=str(instance.settings.storage.path),
            database_sha256=sha256_file(copy),
            row_counts=row_counts(copy, keys.db),
            objects=objects.ObjectStore(instance.backend, keys).contents(),
        )
        write_atomic(staging / MANIFEST, (manifest.to_json() + "\n").encode())
        return manifest

    def run(self) -> str:
        target, repository = self._repository()
        staging = self.paths.staging / CURRENT
        try:
            manifest = self._stage(staging)
            paths = [
                staging,
                *([self.paths.tls] if self.paths.tls.is_dir() else []),
                self.paths.instance_file,
                self.instance.settings.storage.path,
            ]
            snapshot = repository.backup(paths, [], [TAG, f"manifest:{manifest.id}"])
            repository.forget(self.policy, TAG)
        except BackupError as exc:
            raise JobFailed(str(exc)) from None
        finally:
            shutil.rmtree(staging, ignore_errors=True)
        self.write_header_copy(self.instance.vault.header_bytes())
        return (
            f"snapshot {snapshot[:8]} with manifest {manifest.id}: "
            f"{sum(manifest.row_counts.values())} rows, {len(manifest.objects)} objects, "
            f"to {target}"
        )

    def check(self) -> str:
        _, repository = self._repository()
        try:
            repository.check(read_data_subset="5%")
        except BackupError as exc:
            raise JobFailed(str(exc)) from None
        return "repository structure and a 5% sample of its data are intact"

    # ── drill (BAK-005, BAK-006) ────────────────────────────────────────────
    def drill(self) -> str:
        _, repository = self._repository()
        try:
            repository.check(read_all=True)
            snapshots = repository.snapshots(TAG)
        except BackupError as exc:
            raise JobFailed(str(exc)) from None
        if not snapshots:
            raise JobFailed("the repository has no autodo snapshot to restore")
        latest = snapshots[-1]
        scratch = self.paths.staging / f"drill-{secrets.token_hex(6)}"
        scratch.mkdir(mode=0o700, parents=True)
        try:
            try:
                repository.restore(latest.id, scratch)
            except BackupError as exc:
                raise JobFailed(str(exc)) from None
            manifest = _manifest_in(scratch, latest)
            problems = verify_restore(scratch, manifest, self.instance.keys)
            if problems:
                raise JobFailed(f"snapshot {latest.id[:8]} does not verify: " + "; ".join(problems))
            taken = latest.time.isoformat(timespec="seconds")
            return (
                f"restored snapshot {latest.id[:8]} from {taken} "
                f"and verified manifest {manifest.id}"
            )
        finally:
            shutil.rmtree(scratch, ignore_errors=True)


# ── restore from the setup wizard (BAK-009) ─────────────────────────────────
def keys_from_copy(folder: Path, recovery_key: str, instance: Instance) -> Keys:
    """Unwrap the data key from ``<folder>/vault-header.json`` with the recovery key."""
    from autodo.core.vault import decode_recovery_key
    from autodo.instance import LoginFailed, LoginLocked

    copy = folder / HEADER_COPY
    if not copy.is_file():
        raise RestoreFailed(f"{folder} has no {HEADER_COPY}; is this a backup folder of autodo?")
    try:
        header = Header.from_bytes(copy.read_bytes())
    except VaultError as exc:
        raise RestoreFailed(str(exc)) from None
    if instance.recovery_locked():
        raise LoginLocked
    slot = header.recovery_slot
    try:
        if slot is None:
            raise WrongSecret
        data_key = unwrap(header.vault_id, slot, decode_recovery_key(recovery_key))
    except WrongSecret:
        instance.lockout.fail("recovery")
        raise LoginFailed from None
    return Keys(header.vault_id, data_key)


def restore(instance: Instance, folder_text: str, recovery_key: str) -> str:
    """Restore the latest snapshot into an unclaimed instance and verify it (BAK-009.a).

    Everything is restored into a scratch folder and verified first; only then is it moved into
    place. On any failure, nothing restored remains.
    """
    folder = Path(folder_text.strip())
    if not folder.is_absolute():
        raise RestoreFailed(f"{folder} is not an absolute path")
    keys = keys_from_copy(folder, recovery_key, instance)
    paths = instance.paths
    repository = ResticTarget(
        folder / REPOSITORY, lambda: keys.restic_password, executable=instance.options.restic
    )
    if not repository.exists():
        raise RestoreFailed(f"{folder} has no backup repository ({REPOSITORY}/)")
    try:
        snapshots = repository.snapshots(TAG)
    except BackupError as exc:
        raise RestoreFailed(str(exc)) from None
    if not snapshots:
        raise RestoreFailed(f"the backup repository in {folder} has no autodo snapshot")
    latest = snapshots[-1]
    layout = SnapshotLayout.of(latest)
    if layout.storage_in_state:
        storage = paths.root / layout.storage_dir.relative_to(layout.state_dir)
    else:
        storage = layout.storage_dir
        if not storage.is_dir() or any(storage.iterdir()):
            raise RestoreFailed(
                f"the backup's storage folder {storage} must be mounted and empty; mount an empty "
                "folder there and try again"
            )
    scratch = paths.staging / f"restore-{secrets.token_hex(6)}"
    scratch.mkdir(mode=0o700, parents=True)
    moved: list[Path] = []
    try:
        try:
            repository.restore(latest.id, scratch)
        except BackupError as exc:
            raise RestoreFailed(str(exc)) from None
        manifest = _manifest_in(scratch, latest)
        if manifest.vault_id != keys.vault_id:
            raise RestoreFailed("the backup belongs to another vault than its header copy")
        problems = verify_restore(scratch, manifest, keys)
        if problems:
            raise RestoreFailed("the backup does not verify: " + "; ".join(problems))
        restored_state = _restored(scratch, layout.state_dir)
        restored_storage = _restored(scratch, layout.storage_dir)
        settings = InstanceSettings.from_bytes((restored_state / INSTANCE_FILE).read_bytes())
        settings = InstanceSettings(
            settings.instance_id,
            StorageSettings(settings.storage.driver, storage),
            settings.lan,
            settings.hostnames,
        )
        stored = LocalDir(restored_storage)
        if Header.from_bytes(stored.get(HEADER_NAME)).vault_id != keys.vault_id:
            raise RestoreFailed("the restored vault header belongs to another vault")
        # Move into place: storage, database, TLS, and last the instance settings.
        if storage.exists() and not any(storage.iterdir()):
            storage.rmdir()
        storage.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        shutil.move(restored_storage, storage)
        moved.append(storage)
        paths.db.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        shutil.move(restored_state / "backup-staging" / CURRENT / DB_COPY, paths.db)
        moved.append(paths.db)
        if (restored_state / "tls").is_dir():
            if paths.tls.exists():
                shutil.rmtree(paths.tls)
            shutil.move(restored_state / "tls", paths.tls)
            moved.append(paths.tls)
        write_atomic(paths.instance_file, settings.to_bytes())
        moved.append(paths.instance_file)
    except BaseException:
        for path in reversed(moved):
            if path.is_dir():
                shutil.rmtree(path, ignore_errors=True)
            else:
                path.unlink(missing_ok=True)
        if not layout.storage_in_state:
            storage.mkdir(mode=0o700, exist_ok=True)  # leave the mount point as it was
        raise
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    instance.reload()
    instance.attach(keys)
    with instance.store.session() as session:
        session.set_setting(TARGET_SETTING, str(folder), instance.attribution("recovery"))
    taken = latest.time.isoformat(timespec="seconds")
    instance.record(
        "recovery", "restore", f"restored snapshot {latest.id[:8]} from {taken} out of {folder}"
    )
    return f"restored the backup from {taken}"
