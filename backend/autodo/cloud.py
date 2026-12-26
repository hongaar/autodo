"""Cloud storage: connecting a driver, the ``sync`` job, and the cloud header copy.

Spec platform/storage-backends STO-004 to STO-015, design D1 and D6 to D8 of change
`storage-drivers-sync`. The local store (``/state/storage``) stays the working store; the cloud
folder is a mirror the ``sync`` job keeps up to date (D1).

- The chosen driver and the account shown to users are in ``instance.json`` (STO-004); the
  driver's credentials are sealed with the vault's ``cloud`` key in ``/state/cloud`` and never
  written in plain text (STO-014, STO-015).
- A sync uploads missing objects, then, if the data changed, the encrypted database copy, the
  encrypted ``instance.json`` and, last, the encrypted manifest. Only then are older generations
  and unlisted objects removed (STO-008, STO-009).
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import logging
import secrets
import shutil
import threading
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, replace
from datetime import timedelta
from pathlib import Path
from typing import TYPE_CHECKING

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from autodo import running_version
from autodo.adapters.sqlite.backup_copy import (
    content_digest,
    copy_database,
    integrity,
    row_counts,
    sha256_file,
)
from autodo.adapters.state import CloudSettings, write_atomic
from autodo.core import generations, objects, redaction
from autodo.core.generations import GenerationId, Manifest, Observed
from autodo.core.jobs import INTERRUPTED, JobFailed
from autodo.core.lease import merged
from autodo.core.scheduler import BACKUP_DEFAULT, BACKUP_SETTING
from autodo.core.vault import Keys
from autodo.ports.cloud import (
    CloudDriver,
    SignedIn,
    SignIn,
    SignInExpired,
    SignInFailed,
    SignInPrompt,
)
from autodo.ports.storage import (
    FolderTaken,
    InvalidFolderName,
    ObjectMissing,
    StorageBackend,
    StorageError,
    check_folder_path,
    movable,
    within,
)

if TYPE_CHECKING:
    from autodo.instance import Instance

log = logging.getLogger(__name__)

CREDENTIALS = "credentials-{driver}.enc"
CREDENTIALS_AAD = b"autodo/cloud-credentials/v1"
NOT_CONNECTED = "no cloud storage is connected; connect it under Connections in the Back office"


def _register(raw: bytes) -> None:
    """Keep every credential value out of logs, pages and job messages (VLT-004.b)."""
    try:
        data = json.loads(raw)
    except ValueError:
        return
    stack: list[object] = [data]
    while stack:
        item = stack.pop()
        if isinstance(item, dict):
            stack.extend(item.values())  # pyright: ignore[reportUnknownArgumentType]
        elif isinstance(item, list):
            stack.extend(item)  # pyright: ignore[reportUnknownArgumentType]
        elif isinstance(item, str) and len(item) >= 12:
            redaction.register(item)
        if isinstance(item, str) and item.startswith(("{", "[")):
            with contextlib.suppress(ValueError):
                stack.append(json.loads(item))


@dataclass(frozen=True)
class Fetched:
    """A generation downloaded into a scratch folder and checked against its manifest."""

    manifest: Manifest
    database: Path
    """The still-encrypted database copy."""
    objects: dict[str, Path]
    """Downloaded objects (as stored, encrypted) by name; objects already held are left out."""
    problems: list[str]


def fetch_generation(
    backend: StorageBackend,
    keys: Keys,
    gen: GenerationId,
    manifest: Manifest,
    scratch: Path,
    have: Callable[[str], bool] = lambda _: False,
) -> Fetched:
    """Download ``gen`` and every object it lists that ``have`` says is missing, then verify all
    of it as in STO-010 (SHR-001, SHR-007). Raises only :class:`StorageError`."""
    database = scratch / "autodo.db"
    try:
        blob = backend.get(gen.database)
        database.write_bytes(objects.decrypt(keys, gen.database, blob))
        database.chmod(0o600)
    except (ObjectMissing, InvalidTag):
        database.unlink(missing_ok=True)
    found: dict[str, Path] = {}
    observed_objects: dict[str, str | None] = {}
    for index, name in enumerate(manifest.objects):
        if have(name):
            observed_objects[name] = manifest.objects[name]
            continue
        try:
            stored = backend.get(name)
            observed_objects[name] = hashlib.sha256(objects.decrypt(keys, name, stored)).hexdigest()
        except (ObjectMissing, InvalidTag):
            observed_objects[name] = None
            continue
        target = scratch / f"object-{index}"
        target.write_bytes(stored)
        found[name] = target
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
    return Fetched(manifest, database, found, generations.compare(manifest, observed))


def read_manifest(backend: StorageBackend, keys: Keys, gen: GenerationId) -> Manifest:
    try:
        blob = backend.get(gen.manifest)
        return Manifest.from_json(objects.decrypt(keys, gen.manifest, blob).decode())
    except (ObjectMissing, InvalidTag, ValueError, KeyError):
        raise JobFailed(f"the manifest of generation {gen.seq} can't be read") from None


def names_digest(names: Iterable[str]) -> str:
    """A digest of a set of object names; objects are content-addressed, so names suffice."""
    return hashlib.sha256("\n".join(sorted(names)).encode()).hexdigest()


class CloudRefused(Exception):
    """A cloud storage action that may not be done. The message is user-facing; ``code`` is
    stable for the API (API-003)."""

    def __init__(self, message: str, code: str = "refused") -> None:
        super().__init__(message)
        self.code = code


@dataclass
class PendingSignIn:
    driver: str
    by: str
    sign_in: SignIn
    connecting: threading.Thread | None = None
    """Set once the provider approved: the connect runs on this thread (STO-020)."""
    failed: str | None = None


def default_drivers() -> dict[str, CloudDriver]:
    from autodo.adapters.storage.google_drive import GoogleDrive
    from autodo.adapters.storage.proton_drive import ProtonDrive

    return {"proton_drive": ProtonDrive(), "google_drive": GoogleDrive()}


class CloudService:
    def __init__(self, instance: Instance, drivers: Mapping[str, CloudDriver]) -> None:
        self.instance = instance
        self.drivers = dict(drivers)
        self._pending: PendingSignIn | None = None
        self._lock = threading.RLock()
        self._backend: StorageBackend | None = None
        self._others: dict[str, StorageBackend] = {}
        """The other connected services, opened when their papers folder is used (STO-019)."""
        self._digests: dict[str, str] = {}
        """Object name → sha256 of its content. Objects are content-addressed, so this never
        goes stale; it saves decrypting every object on every sync."""

    # ── state ───────────────────────────────────────────────────────────────
    def credentials_path(self, driver: str) -> Path:
        """Each service's sign-in is sealed on its own (STO-019)."""
        return self.instance.paths.root / "cloud" / CREDENTIALS.format(driver=driver)

    @property
    def credentials_file(self) -> Path:
        """The sealed sign-in of the service the backup goes to."""
        found = self.settings()
        return self.credentials_path(found.driver if found is not None else "none")

    def settings(self) -> CloudSettings | None:
        """The service the backup goes to, or ``None`` (STO-018)."""
        return self.instance.settings.cloud

    def connected(self) -> bool:
        """Whether the backup goes to a connected service."""
        return self.settings() is not None and self.credentials_file.is_file()

    def services(self) -> list[CloudSettings]:
        """Every connected service, in the order they were connected (STO-019)."""
        return [
            d for d in self.instance.settings.drives if self.credentials_path(d.driver).is_file()
        ]

    def service(self, driver: str) -> CloudSettings | None:
        return next((d for d in self.services() if d.driver == driver), None)

    def label_of(self, driver: str) -> str:
        found = self.drivers.get(driver)
        return driver if found is None else found.label

    def driver(self) -> CloudDriver | None:
        found = self.settings()
        return None if found is None else self.drivers.get(found.driver)

    def label(self) -> str | None:
        driver = self.driver()
        return None if driver is None else driver.label

    def folder(self) -> str | None:
        """The backup's vault folder, as a path from the top of its service (STO-023)."""
        found = self.settings()
        if found is None or not self.instance.unlocked:
            return None
        return self.folder_of(found.driver)

    def folder_of(self, driver: str) -> str | None:
        """A connected service's vault folder path: the one a user chose, or the default."""
        found, made = self.service(driver), self.drivers.get(driver)
        if made is None or not self.instance.unlocked:
            return None
        return (found.backup if found is not None else "") or made.folder(
            self.instance.keys.vault_id
        )

    def _backup_path(self, driver: str) -> str:
        found = self.service(driver)
        return found.backup if found is not None else ""

    def choices(self) -> list[tuple[str, str]]:
        """The services this install can sign in to (STO-026.a)."""
        return [(name, d.label) for name, d in self.drivers.items() if d.can_sign_in()]

    # ── credentials, sealed with the vault (STO-014, STO-015) ───────────────
    def _seal(self, raw: bytes, driver: str | None = None) -> None:
        _register(raw)
        nonce = secrets.token_bytes(12)
        blob = nonce + AESGCM(self.instance.keys.cloud).encrypt(nonce, raw, CREDENTIALS_AAD)
        write_atomic(
            self.credentials_file if driver is None else self.credentials_path(driver), blob
        )

    def _sealer(self, driver: str) -> Callable[[bytes], None]:
        """Where a driver stores a refreshed sign-in: its own sealed file."""
        return lambda raw: self._seal(raw, driver)

    def credentials(self, driver: str | None = None) -> bytes:
        """The sealed sign-in, by default the backup's, to list or open another vault folder of
        the account (SHR-011, SHR-014)."""
        return self._unseal(driver)

    def _unseal(self, driver: str | None = None) -> bytes:
        try:
            path = self.credentials_file if driver is None else self.credentials_path(driver)
            blob = path.read_bytes()
        except FileNotFoundError:
            raise JobFailed(NOT_CONNECTED) from None
        try:
            raw = AESGCM(self.instance.keys.cloud).decrypt(blob[:12], blob[12:], CREDENTIALS_AAD)
        except InvalidTag:
            raise JobFailed("the stored cloud sign-in can't be read; connect again") from None
        _register(raw)
        return raw

    def backend(self) -> StorageBackend:
        """The cloud folder, opened with the sealed credentials."""
        with self._lock:
            if self._backend is not None:
                return self._backend
            found, driver = self.settings(), self.driver()
            if found is None or driver is None or not self.connected():
                raise JobFailed(NOT_CONNECTED)
            try:
                self._backend = driver.open(
                    self._unseal(),
                    self.instance.keys.vault_id,
                    self._sealer(found.driver),
                    self._backup_path(found.driver),
                )
            except SignInExpired as exc:
                raise JobFailed(f"{exc} (Connections in the Back office)") from None
            except StorageError as exc:
                raise JobFailed(str(exc)) from None
            self._name_papers(self._backend, found.driver)
            return self._backend

    def _name_papers(self, backend: object, driver: str) -> None:
        found = self.service(driver)
        if found is not None and hasattr(backend, "papers_path"):
            backend.papers_path = found.papers  # type: ignore[attr-defined]

    def backend_of(self, name: str) -> StorageBackend:
        """Any connected service's folder, opened with its own sealed sign-in (STO-019): the
        papers may be kept on a service the backup does not go to (ARC-014.d)."""
        found = self.settings()
        if found is not None and found.driver == name:
            return self.backend()
        with self._lock:
            opened = self._others.get(name)
            if opened is not None:
                return opened
            driver = self.drivers.get(name)
            if driver is None or self.service(name) is None:
                raise JobFailed(f"{self.label_of(name)} is not connected")
            try:
                opened = driver.open(
                    self._unseal(name),
                    self.instance.keys.vault_id,
                    self._sealer(name),
                    self._backup_path(name),
                )
            except SignInExpired as exc:
                raise JobFailed(f"{exc} (Connections in the Back office)") from None
            except StorageError as exc:
                raise JobFailed(str(exc)) from None
            self._name_papers(opened, name)
            self._others[name] = opened
            return opened

    def _path(self, name: str, folder: str) -> tuple[CloudSettings, str]:
        found = self.service(name)
        if found is None:
            raise CloudRefused(f"{self.label_of(name)} is not connected", "not_connected")
        try:
            return found, check_folder_path(folder)
        except InvalidFolderName:
            raise CloudRefused("that folder can't be used", "invalid") from None

    def _moving(self, name: str, move: Callable[[StorageBackend], None]) -> None:
        """Run a folder move on a service's folder; refusals carry a stable code."""
        try:
            backend = self.backend_of(name)
        except JobFailed as exc:
            raise CloudRefused(str(exc), "unreachable") from None
        if movable(backend) is None:
            raise CloudRefused("this service's folders can't move", "refused")
        try:
            move(backend)
        except FolderTaken:
            raise CloudRefused("there is already a folder there", "taken") from None
        except StorageError as exc:
            raise CloudRefused(f"the folder could not be moved: {exc}", "failed") from None

    def _save_drive(self, name: str, **changes: str) -> None:
        with self._lock:
            drives = tuple(
                replace(d, **changes) if d.driver == name else d
                for d in self.instance.settings.drives
            )
            backup = self.settings()
            self.instance.set_cloud(
                replace(backup, **changes) if backup and backup.driver == name else backup,
                drives,
            )

    def set_papers_folder(self, name: str, folder: str, by: str) -> None:
        """Choose a service's papers folder, a path from its top (STO-022): the folder moves
        there with everything in it, and nothing is deleted."""
        found, cleaned = self._path(name, folder)
        old = found.papers
        if cleaned == old:
            return
        vault = self.folder_of(name) or ""
        if within(cleaned, old) or within(cleaned, vault) or within(vault, cleaned):
            raise CloudRefused("that folder is inside one of autodo's folders", "inside")

        def move(backend: StorageBackend) -> None:
            mover = movable(backend)
            assert mover is not None  # noqa: S101 - checked by _moving
            mover.papers_move(cleaned)
            backend.papers_path = cleaned  # type: ignore[attr-defined]

        self._moving(name, move)
        self._save_drive(name, papers=cleaned)
        facts = {"service": self.label_of(name), "folder": cleaned, "was": old}
        self.instance.record(f"user:{by}", "setting", "cloud.papers_folder", facts)

    def shared(self) -> bool:
        """Whether another computer uses this data now (SHR-002), so the vault folder stays put."""
        sharing = self.instance.sharing
        if not sharing.holds_lease():
            return True
        return any(p.live and not p.this for p in sharing.peers())

    def set_backup_folder(self, name: str, folder: str, by: str) -> None:
        """Choose a service's vault folder, a path from its top (STO-023): it moves there with
        everything in it while no ``sync`` runs, and nothing is deleted. Refused while another
        computer uses the data, which would lose track of it."""
        found, cleaned = self._path(name, folder)
        old = self.folder_of(name) or ""
        if cleaned == old:
            return
        if within(cleaned, old) or within(cleaned, found.papers) or within(found.papers, cleaned):
            raise CloudRefused("that folder is inside one of autodo's folders", "inside")
        backup = self.settings()
        is_backup = backup is not None and backup.driver == name
        lock = self.instance.sharing.lock if is_backup else contextlib.nullcontext()
        with lock:
            if is_backup and self.shared():
                raise CloudRefused("another computer uses this data", "shared")

            def move(backend: StorageBackend) -> None:
                mover = movable(backend)
                assert mover is not None  # noqa: S101 - checked by _moving
                mover.move_folder(cleaned)

            self._moving(name, move)
            self._save_drive(name, backup=cleaned)
        facts = {"service": self.label_of(name), "folder": cleaned, "was": old}
        self.instance.record(f"user:{by}", "setting", "cloud.backup_folder", facts)

    # ── connecting (STO-006) ────────────────────────────────────────────────
    def start(self, driver_name: str, by: str) -> SignInPrompt:
        driver = self.drivers.get(driver_name)
        if driver is None:
            raise CloudRefused("choose Proton Drive or Google Drive")
        if any(d.driver == driver_name for d in self.services()):
            raise CloudRefused(f"{driver.label} is already connected")
        with self._lock:
            self.cancel()
            try:
                sign_in = driver.start_sign_in()
            except SignInFailed as exc:
                log.warning("%s sign-in did not start: %s", driver.label, exc)
                raise CloudRefused(str(exc), exc.reason) from None
            self._pending = PendingSignIn(driver_name, by, sign_in)
            return sign_in.prompt

    def pending(self) -> PendingSignIn | None:
        return self._pending

    def connecting(self) -> bool:
        """Whether the provider approved and the connect is still running (STO-020)."""
        pending = self._pending
        return pending is not None and pending.connecting is not None

    def cancel(self) -> None:
        with self._lock:
            pending = self._pending
            if pending is not None and pending.connecting is not None:
                return  # the provider approved; the connect finishes on its own
            self._pending = None
        if pending is not None:
            try:
                pending.sign_in.cancel()
            except Exception:
                log.exception("cancelling a cloud sign-in failed")

    def poll(self) -> bool:
        """``True`` once connected; ``False`` while waiting for the provider or while the connect
        runs in the background (STO-020). Raises :class:`CloudRefused`."""
        with self._lock:
            pending = self._pending
            if pending is None:
                if self.services():
                    return True
                raise CloudRefused("no sign-in is in progress; start again")
            if pending.connecting is not None:
                if pending.connecting.is_alive():
                    return False
                self._pending = None
                if pending.failed is not None:
                    raise CloudRefused(pending.failed)
                return True
            try:
                signed = pending.sign_in.poll()
            except SignInFailed as exc:
                self._pending = None
                raise CloudRefused(str(exc)) from None
            if signed is None:
                return False

            def run() -> None:
                try:
                    self._connect(pending.driver, signed, pending.by)
                except CloudRefused as exc:
                    pending.failed = str(exc)
                except Exception:
                    log.exception("connecting cloud storage failed")
                    pending.failed = f"{self.label_of(pending.driver)} could not be connected"

            pending.connecting = threading.Thread(target=run, name="cloud-connect", daemon=True)
            pending.connecting.start()
            return False

    def connect_signed(self, driver_name: str, signed: SignedIn, by: str) -> None:
        """Connect with a sign-in made earlier in the setup wizard (SHR-001.e)."""
        self._connect(driver_name, signed, by)

    def _connect(self, driver_name: str, signed: SignedIn, by: str) -> None:
        driver = self.drivers[driver_name]
        try:
            backend = driver.open(
                signed.credentials, self.instance.keys.vault_id, self._sealer(driver_name)
            )
            backend.put(generations.VAULT_HEADER, self.instance.vault.header_bytes())
        except StorageError as exc:
            raise CloudRefused(f"{driver.label} could not be used: {exc}") from None
        self._seal(signed.credentials, driver_name)
        added = CloudSettings(driver_name, signed.account)
        others = tuple(d for d in self.instance.settings.drives if d.driver != driver_name)
        becomes_backup = not self.connected()
        with self._lock:
            self.instance.set_cloud(added if becomes_backup else self.settings(), (*others, added))
            if becomes_backup:
                self._backend = backend
                self._digests = {}
            else:
                self._others[driver_name] = backend
            self._name_papers(backend, driver_name)
        self.instance.record(
            f"user:{by}",
            "setting",
            "cloud.connected",
            {"service": driver.label, "account": signed.account},
        )
        if becomes_backup:
            self._start_lease()

    def _start_lease(self) -> None:
        # A lone instance holds the write lease at once (SHR-002, design D5).
        try:
            self.instance.sharing.ensure_started()
        except Exception:  # pragma: no cover - the lease loop retries
            log.exception("the write lease could not be taken after connecting")

    def adopt(self, credentials: bytes) -> None:
        """Seal a sign-in made before this vault was unlocked, when using existing data
        (SHR-001, SHR-011); ``instance.json`` already names the driver."""
        with self._lock:
            self._backend = None
            self._digests = {}
        self._seal(credentials)

    def disconnect(self, by: str, driver: str | None = None) -> None:
        """Forget one service's sign-in, by default the backup's; nothing in its folder is
        deleted (STO-018.b, STO-019.b)."""
        found = self.settings()
        name = driver if driver is not None else (found.driver if found is not None else None)
        if name is None:
            return
        label = self.label_of(name)
        was_backup = found is not None and found.driver == name
        with self._lock:
            self.credentials_path(name).unlink(missing_ok=True)
            self._others.pop(name, None)
            rest = tuple(d for d in self.instance.settings.drives if d.driver != name)
            if was_backup:
                self._backend = None
                self._digests = {}
            self.instance.set_cloud(None if was_backup else found, rest)
        if was_backup:
            self.instance.sharing.forget()
        self.instance.record(
            f"user:{by}",
            "setting",
            "cloud.disconnected",
            {"service": label},
        )
        if self.instance.unlocked:
            self.instance.paper_copy.forget(name, by, label)

    def set_backup(self, driver: str | None, by: str) -> None:
        """Send the backup to another connected service, or nowhere (STO-018.d). The old
        folder is left as it is."""
        found = self.settings()
        if (found.driver if found is not None else None) == driver:
            return
        target = None
        if driver is not None:
            target = next((d for d in self.services() if d.driver == driver), None)
            if target is None:
                raise CloudRefused(f"{self.label_of(driver)} is not connected")
        with self._lock:
            self._backend = None
            self._digests = {}
            self.instance.set_cloud(target)
        self.instance.sharing.forget()
        if target is None:
            self.instance.record(f"user:{by}", "setting", "cloud.no_backup")
        else:
            facts = {"service": self.label_of(target.driver)}
            self.instance.record(f"user:{by}", "setting", "cloud.backup_to", facts)
        if target is not None:
            self._start_lease()

    def skip(self, by: str) -> None:
        self.instance.record(f"user:{by}", "setting", "cloud.skipped")

    def header_changed(self, header: bytes) -> None:
        """Keep the cloud ``vault.json`` equal to the live header (STO-007.c)."""
        if not self.connected():
            return
        self.backend().put(generations.VAULT_HEADER, header)

    # ── jobs ────────────────────────────────────────────────────────────────
    def interval(self) -> timedelta:
        """How often ``sync`` runs (STO-027)."""
        with self.instance.store.session() as session:
            raw = session.get_setting(BACKUP_SETTING)
        return timedelta(minutes=int(raw) if raw else BACKUP_DEFAULT)

    def work(self, job: str, interrupted: Callable[[], bool]) -> Callable[[], str]:
        if job != "sync":
            raise ValueError(f"unknown job {job}")
        return lambda: self.sync(interrupted)

    def _digest(self, name: str, blob: bytes) -> str:
        found = self._digests.get(name)
        if found is None:
            try:
                content = objects.decrypt(self.instance.keys, name, blob)
            except InvalidTag:
                raise JobFailed(f"local object {name} does not decrypt") from None
            found = self._digests[name] = hashlib.sha256(content).hexdigest()
        return found

    def _read_manifest(self, backend: StorageBackend, gen: GenerationId) -> Manifest:
        return read_manifest(backend, self.instance.keys, gen)

    def sync(self, interrupted: Callable[[], bool] = lambda: False) -> str:
        """On the lease holder, publish (STO-008); on a reader, import the newest generation
        instead (STO-008.d, SHR-004)."""
        sharing = self.instance.sharing
        with sharing.lock:
            if not sharing.holds_lease():
                return sharing.refresh()
            return self.publish(interrupted)

    def publish(
        self,
        interrupted: Callable[[], bool] = lambda: False,
        force: bool = False,
        descends_from: Mapping[str, int] | None = None,
    ) -> str:
        """Upload what's missing, then publish a generation if anything changed (STO-008).
        ``force`` publishes even without a change, descending also from ``descends_from`` (a
        fork resolution, SHR-008.b)."""
        instance = self.instance
        sharing = instance.sharing
        keys = instance.keys
        backend = self.backend()
        local = instance.backend
        base = sharing.base()

        def check() -> None:
            if interrupted():
                raise JobFailed(INTERRUPTED)

        try:
            names = [n for n in backend.list() if not n.startswith(generations.INBOX)]
            header = instance.vault.header_bytes()
            if (
                generations.VAULT_HEADER not in names
                or backend.get(generations.VAULT_HEADER) != header
            ):
                backend.put(generations.VAULT_HEADER, header)
            present = set(names)
            local_objects = local.list(objects.PREFIX)
            listed: dict[str, str] = {}
            uploaded = 0
            for name in local_objects:
                check()
                blob = local.get(name)
                listed[name] = self._digest(name, blob)
                if name not in present:
                    backend.put(name, blob)
                    uploaded += 1
            newest = generations.newest(names, instance.instance_id)
            staging = instance.paths.staging / f"sync-{secrets.token_hex(6)}"
            staging.mkdir(mode=0o700, parents=True)
            try:
                copy = staging / "autodo.db"
                copy_database(instance.paths.db, copy, keys.db)
                check_result = integrity(copy, keys.db)
                if check_result != "ok":
                    raise JobFailed(f"the database copy failed its integrity check: {check_result}")
                digest = content_digest(copy, keys.db)
                if not force and base is not None and base.content:
                    if base.content == digest and base.objects == names_digest(listed):
                        seq = base.vector.get(instance.instance_id) or (newest and newest.seq)
                        return (
                            f"everything is up to date (generation {seq or 0}); "
                            f"{uploaded} objects uploaded"
                        )
                elif not force and newest is not None:
                    previous = self._read_manifest(backend, newest)
                    if previous.content_sha256 == digest and previous.objects == listed:
                        sharing.published(previous, digest, names_digest(listed))
                        return (
                            f"everything is up to date (generation {newest.seq}); "
                            f"{uploaded} objects uploaded"
                        )
                check()
                gen = generations.next_generation(names, instance.instance_id)
                vector = merged(
                    base.vector if base is not None else {},
                    descends_from or {},
                    {instance.instance_id: gen.seq},
                )
                manifest = Manifest(
                    id=gen.stem,
                    created_at=instance.clock(),
                    app_version=running_version(),
                    instance_id=instance.instance_id,
                    vault_id=keys.vault_id,
                    database_sha256=sha256_file(copy),
                    content_sha256=digest,
                    row_counts=row_counts(copy, keys.db),
                    objects=listed,
                    descends_from=vector,
                )
                backend.put(gen.database, objects.encrypt(keys, gen.database, copy.read_bytes()))
            finally:
                shutil.rmtree(staging, ignore_errors=True)
            about = {
                "name": instance.instance_name(),
                "app_version": running_version(),
                "last_sync": manifest.created_at.isoformat(),
            }
            target = generations.instance_file(instance.instance_id)
            backend.put(target, objects.encrypt(keys, target, json.dumps(about).encode()))
            check()
            backend.put(
                gen.manifest, objects.encrypt(keys, gen.manifest, manifest.to_json().encode())
            )
            sharing.published(manifest, digest, names_digest(listed))
            after = backend.list()
            plan = generations.cleanup(
                after,
                instance.instance_id,
                manifest,
                gen,
                local_objects,
                sharing.listed_elsewhere(backend, after),
            )
            for name in (*plan.generations, *plan.objects):
                with contextlib.suppress(ObjectMissing):
                    backend.delete(name)
        except SignInExpired as exc:
            raise JobFailed(f"{exc} (Connections in the Back office)") from None
        except StorageError as exc:
            raise JobFailed(str(exc)) from None
        return (
            f"{generations.PUBLISHED} {gen.seq}: {sum(manifest.row_counts.values())} rows, "
            f"{len(listed)} objects ({uploaded} uploaded), to {self.label()}"
        )
