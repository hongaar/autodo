"""Using existing data from cloud storage: joining, restoring and replacing (SHR-001, SHR-011).

Design D7 and D10 of change `cloud-sharing-lease`. A :class:`Source` holds a cloud sign-in in
memory; the user picks one of the account's vault folders and unlocks it. The newest generation
and its objects are downloaded into a staging folder in ``/state`` and verified (STO-010) before
anything else is written; then the staged storage folder and database are moved into place.

- **Join**: a user's own password; the instance joins as a reader and the holder registers it.
- **Restore**: the recovery key and a new password; only while no other computer holds the lease
  with a live heartbeat (SHR-001.f), and the instance then claims the lease as a takeover would.
- **Replace** (SHR-011): the same on an instance that already has data, from the Cloud storage
  page. Its own data is removed only after the new data is verified and in place.
"""

from __future__ import annotations

import contextlib
import json
import secrets
import shutil
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING

from cryptography.exceptions import InvalidTag

from autodo import running_version
from autodo.adapters.state import CloudSettings, InstanceSettings, StorageSettings, save_settings
from autodo.adapters.storage.local_dir import DRIVER as LOCAL_DIR
from autodo.adapters.storage.local_dir import LocalDir
from autodo.cloud import CloudRefused, fetch_generation, names_digest
from autodo.core import auth, generations, lease, objects
from autodo.core.generations import GenerationId, Manifest
from autodo.core.jobs import JobFailed
from autodo.core.lease import LeaseRecord, State
from autodo.core.vault import HEADER_NAME, Header, Keys, Vault, VaultError, WrongSecret
from autodo.ports.cloud import CloudDriver, open_at
from autodo.ports.storage import (
    Capabilities,
    InvalidFolderName,
    ObjectInfo,
    ObjectMissing,
    StorageBackend,
    StorageError,
    check_folder_path,
)
from autodo.sharing import Base, Local

if TYPE_CHECKING:
    from autodo.instance import Instance

GENERIC = "That user name, password or recovery key is not right for this data."
MAX_ATTEMPTS = 5
"""Wrong attempts per sign-in before it refuses; kept in memory, so nothing is written to
``/state`` before an unlock succeeds (SHR-001.c)."""


class _HeaderOnly:
    """A vault header held in memory, to unlock it before anything is written (SHR-001.c)."""

    driver = "memory"
    capabilities = Capabilities()

    def __init__(self, header: bytes) -> None:
        self.header = header
        self.at = datetime.now(UTC)

    def describe(self) -> str:
        return "a vault header in memory"

    def get(self, name: str) -> bytes:
        if name != HEADER_NAME:
            raise ObjectMissing(name)
        return self.header

    def put(self, name: str, data: bytes) -> None:
        raise StorageError("read-only")

    def list(self, prefix: str = "") -> list[str]:
        return [HEADER_NAME] if HEADER_NAME.startswith(prefix) else []

    def delete(self, name: str) -> None:
        raise StorageError("read-only")

    def stat(self, name: str) -> ObjectInfo | None:
        return ObjectInfo(name, len(self.header), self.at) if name == HEADER_NAME else None


def unsaved(instance: Instance) -> str | None:
    """When this computer's changes that no cloud copy holds began, for the acknowledgement of
    SHR-011.b; ``None`` when the cloud copy holds everything (or this computer is a reader)."""
    histories = instance.histories()
    run = histories.get("sync")
    last = None if run is None else run.last_success
    since = (
        "it was set up"
        if last is None
        else (last.finished_at or last.started_at).strftime("%Y-%m-%d %H:%M UTC")
    )
    if not instance.cloud.connected():
        return since
    sharing = instance.sharing
    if not sharing.holds_lease():
        return None
    local = sharing.local()
    return since if local is None or sharing.dirty(local) else None


class RestoreFailed(Exception):
    """Using existing data did not work; nothing was kept. The message is user-facing."""


@dataclass(frozen=True)
class Unlocked:
    """A vault folder unlocked in memory, its newest generation chosen."""

    vault_id: str
    keys: Keys
    header: bytes
    user: str
    recovery: bool
    gen: GenerationId
    manifest: Manifest
    holder: LeaseRecord | None
    """Who holds that vault's lease, if anyone (SHR-001.b, SHR-001.f)."""
    holder_live: bool


class Source:
    """A cloud account signed in for using its existing data; credentials stay in memory."""

    def __init__(
        self, instance: Instance, driver: CloudDriver, credentials: bytes, account: str
    ) -> None:
        self.instance = instance
        self.driver = driver
        self.credentials = credentials
        self.account = account
        self._failures = 0
        self.paths: dict[str, str] = {}
        """Vault folders found by a typed path, by vault id (STO-024)."""

    def _save(self, raw: bytes) -> None:
        self.credentials = raw

    def vaults(self, exclude: str | None = None) -> list[str]:
        """The account's vault folders (SHR-001.e), without ``exclude`` (SHR-011.d)."""
        try:
            found = self.driver.vaults(self.credentials, self._save)
        except StorageError as exc:
            raise RestoreFailed(f"{self.driver.label} could not be read: {exc}") from None
        return [v for v in dict.fromkeys([*found, *self.paths]) if v != exclude]

    def look(self, path: str) -> str:
        """Find a vault folder by its path from the top of the service, for a driver that finds
        them by path (STO-024); its vault id, which :meth:`vaults` lists from then on."""
        try:
            cleaned = check_folder_path(path)
        except InvalidFolderName:
            raise RestoreFailed("that folder can't be used") from None
        try:
            backend = open_at(self.driver, self.credentials, cleaned, self._save)
            header = None if backend is None else backend.get(generations.VAULT_HEADER)
        except (ObjectMissing, StorageError):
            header = None
        try:
            found = None if header is None else Header.from_bytes(header).vault_id
        except VaultError:
            found = None
        if found is None:
            raise RestoreFailed(f"there is no autodo data in “{cleaned}”")
        self.paths[found] = cleaned
        return found

    def users(self, vault_id: str) -> list[str]:
        """The login names of a vault folder, from its header, to show it before unlocking
        (SHR-014); none when it holds no readable header."""
        try:
            header = self.folder(vault_id).get(generations.VAULT_HEADER)
            return list(Header.from_bytes(header).users)
        except (ObjectMissing, StorageError, VaultError):
            return []

    def folder(self, vault_id: str) -> StorageBackend:
        try:
            return self.driver.open(
                self.credentials, vault_id, self._save, self.paths.get(vault_id, "")
            )
        except StorageError as exc:
            raise RestoreFailed(f"{self.driver.label} could not be read: {exc}") from None

    def unlock(
        self,
        vault_id: str,
        user: str,
        password: str = "",
        recovery_key: str = "",
        new_password: str = "",
        new_password2: str = "",
    ) -> Unlocked:
        """Unlock ``vault_id`` with ``user``'s password, or with the recovery key, in which case a
        valid new password for ``user`` is needed too (SHR-001.a, SHR-001.c)."""
        instance = self.instance
        if vault_id not in self.vaults():
            raise RestoreFailed("that data is not in this cloud account")
        recovery = bool(recovery_key.strip())
        if recovery:
            try:
                auth.check_new_password(new_password, new_password2)
            except auth.Rejected as exc:
                raise RestoreFailed(str(exc)) from None
        if self._failures >= MAX_ATTEMPTS:
            raise RestoreFailed("Too many wrong attempts. Sign in to cloud storage again.")
        backend = self.folder(vault_id)
        try:
            header = backend.get(generations.VAULT_HEADER)
        except (ObjectMissing, StorageError):
            raise RestoreFailed("that folder holds no autodo data") from None
        vault = Vault(_HeaderOnly(header), instance.options.kdf)
        try:
            keys = (
                vault.unlock_recovery(recovery_key)
                if recovery
                else vault.unlock_user(user, password)
            )
            if recovery and user not in vault.header().users:
                raise WrongSecret
        except WrongSecret:
            self._failures += 1
            raise RestoreFailed(GENERIC) from None
        names = self._list(backend)
        gen, manifest = self._newest(backend, keys, names)
        records = self._records(backend, keys, names)
        now = instance.clock()
        holder = lease.holder(records, now)
        live = holder is not None and lease.live(holder, now)
        if recovery and live:
            assert holder is not None  # noqa: S101 - live implies a holder
            raise RestoreFailed(
                "a new password can only be set while no other computer is making changes; "
                f"{holder.user or 'someone'} is making changes on {holder.machine}"
            )
        return Unlocked(vault_id, keys, header, user, recovery, gen, manifest, holder, live)

    @staticmethod
    def _list(backend: StorageBackend) -> list[str]:
        try:
            return backend.list()
        except StorageError as exc:
            raise RestoreFailed(str(exc)) from None

    @staticmethod
    def _newest(
        backend: StorageBackend, keys: Keys, names: list[str]
    ) -> tuple[GenerationId, Manifest]:
        tips: dict[str, tuple[GenerationId, Manifest]] = {}
        for gen in generations.complete(names):
            current = tips.get(gen.instance_id)
            if current is not None and current[0].seq > gen.seq:
                continue
            try:
                text = objects.decrypt(keys, gen.manifest, backend.get(gen.manifest)).decode()
                tips[gen.instance_id] = (gen, Manifest.from_json(text))
            except (ObjectMissing, InvalidTag, ValueError, KeyError, StorageError):
                continue
        if not tips:
            raise RestoreFailed("that folder holds no complete copy of the data yet")
        heads = lease.heads({i: m.vector for i, (_, m) in tips.items()})
        return max((tips[i] for i in heads), key=lambda t: t[1].created_at)

    @staticmethod
    def _records(backend: StorageBackend, keys: Keys, names: list[str]) -> list[LeaseRecord]:
        found: list[LeaseRecord] = []
        for name in names:
            if lease.instance_of(name) is None:
                continue
            with contextlib.suppress(ObjectMissing, InvalidTag, ValueError, KeyError, StorageError):
                text = objects.decrypt(keys, name, backend.get(name)).decode()
                found.append(LeaseRecord.from_json(text))
        return found

    # ── staging (SHR-001.d) ─────────────────────────────────────────────────
    def stage(self, unlocked: Unlocked, new_password: str = "") -> Path:
        """Download and verify into a staging folder; return it. Raises :class:`RestoreFailed`
        with every difference, leaving nothing behind."""
        instance = self.instance
        backend = self.folder(unlocked.vault_id)
        staging = instance.paths.staging / f"restore-{secrets.token_hex(6)}"
        (staging / "storage").mkdir(mode=0o700, parents=True)
        try:
            try:
                fetched = fetch_generation(
                    backend, unlocked.keys, unlocked.gen, unlocked.manifest, staging
                )
            except StorageError as exc:
                raise RestoreFailed(f"{self.driver.label} could not be read: {exc}") from None
            if fetched.problems:
                problems = "; ".join(fetched.problems)
                raise RestoreFailed(f"the cloud copy does not verify: {problems}")
            store = LocalDir(staging / "storage")
            store.put(HEADER_NAME, unlocked.header)
            for name, path in fetched.objects.items():
                store.put(name, path.read_bytes())
                path.unlink()
            if unlocked.recovery:
                Vault(store, instance.options.kdf).set_user_password(
                    unlocked.keys, unlocked.user, new_password
                )
            fetched.database.replace(staging / "autodo.db")
        except BaseException:
            shutil.rmtree(staging, ignore_errors=True)
            raise
        return staging

    # ── committing ──────────────────────────────────────────────────────────
    def commit_fresh(
        self, unlocked: Unlocked, staging: Path, machine: str, language: str = "en"
    ) -> None:
        """Put the staged data in place on a fresh instance (SHR-001, CFG-020)."""
        instance = self.instance
        paths = instance.paths
        storage = paths.default_storage
        if storage.exists() and any(storage.iterdir()):
            shutil.rmtree(staging, ignore_errors=True)
            raise RestoreFailed(f"{storage} is not empty")
        try:
            storage.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            if storage.exists():
                storage.rmdir()
            (staging / "storage").replace(storage)
            paths.db.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            (staging / "autodo.db").replace(paths.db)
            settings = InstanceSettings(
                secrets.token_hex(16),
                StorageSettings(LOCAL_DIR, storage),
                cloud=self._service(unlocked),
                drives=(self._service(unlocked),),
                written_by_version=running_version(),
                language=language,
            )
            save_settings(paths, settings)
            instance.reload()
            instance.attach(unlocked.keys)
            self._adopt(unlocked, machine)
        except BaseException:
            instance.close()
            paths.instance_file.unlink(missing_ok=True)
            shutil.rmtree(paths.db.parent, ignore_errors=True)
            shutil.rmtree(storage, ignore_errors=True)
            shutil.rmtree(paths.root / "cloud", ignore_errors=True)
            instance.reload()
            raise
        finally:
            shutil.rmtree(staging, ignore_errors=True)

    def commit_replace(self, unlocked: Unlocked, staging: Path) -> None:
        """Replace this instance's data with the staged vault (SHR-011.a). Its own settings in
        ``/state`` stay; its own data is removed once the new data is in place."""
        instance = self.instance
        paths = instance.paths
        old_settings = instance.settings
        machine = instance.instance_name()
        storage = old_settings.storage.path
        retired = paths.staging / f"replaced-{secrets.token_hex(6)}"
        retired.mkdir(mode=0o700, parents=True)
        instance.sharing.stop_loop()
        instance.close()
        try:
            storage.replace(retired / "storage")
            paths.db.parent.replace(retired / "db")
            cloud_dir = paths.root / "cloud"
            if cloud_dir.exists():
                cloud_dir.replace(retired / "cloud")
            (staging / "storage").replace(storage)
            paths.db.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            (staging / "autodo.db").replace(paths.db)
            settings = replace(
                old_settings,
                instance_id=secrets.token_hex(16),
                cloud=self._service(unlocked),
                drives=(self._service(unlocked),),
            )
            save_settings(paths, settings)
            instance.reload()
            instance.sharing.forget()
            instance.attach(unlocked.keys)
            self._adopt(unlocked, machine)
        except BaseException:
            instance.close()
            for name, target in (
                ("storage", storage),
                ("db", paths.db.parent),
                ("cloud", paths.root / "cloud"),
            ):
                if (retired / name).exists():
                    shutil.rmtree(target, ignore_errors=True)
                    (retired / name).replace(target)
            save_settings(paths, old_settings)
            instance.reload()
            raise
        finally:
            shutil.rmtree(staging, ignore_errors=True)
        shutil.rmtree(retired, ignore_errors=True)
        instance.sessions.end_all()

    def _service(self, unlocked: Unlocked) -> CloudSettings:
        """The service as it is kept in ``instance.json``, with a vault folder found by path."""
        found = CloudSettings(self.driver.name, self.account)
        return replace(found, backup=self.paths.get(unlocked.vault_id, ""))

    def _adopt(self, unlocked: Unlocked, machine: str) -> None:
        """Seal the sign-in under the new vault and store the local lease state: a reader that
        joined, or, after a recovery-key restore, a claim (SHR-001.a, SHR-001.b)."""
        instance = self.instance
        instance.cloud.adopt(self.credentials)
        manifest = unlocked.manifest
        base = Base(manifest.vector, manifest.content_sha256, names_digest(manifest.objects))
        sharing = instance.sharing
        sharing.forget()
        sharing.note_user(unlocked.user)
        sharing.save_local(Local(State.READING, None, machine, unlocked.user, base))
        try:
            if unlocked.recovery:
                facts = json.dumps({"machine": machine, "name": unlocked.user})
                sharing.claim(["recovery", "restore", "computer.restored", facts, unlocked.user])
            else:
                sharing.tick()
        except (JobFailed, StorageError, CloudRefused):
            # The data is in place; the lease loop retries the claim or heartbeat later.
            pass
