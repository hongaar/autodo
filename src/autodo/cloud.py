"""Cloud storage: connecting a driver, the ``sync`` and ``drill`` jobs, and the cloud header copy.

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
from dataclasses import dataclass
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
from autodo.core.vault import Keys
from autodo.ports.cloud import (
    CloudDriver,
    SignedIn,
    SignIn,
    SignInExpired,
    SignInFailed,
    SignInPrompt,
)
from autodo.ports.storage import ObjectMissing, StorageBackend, StorageError

if TYPE_CHECKING:
    from autodo.instance import Instance

log = logging.getLogger(__name__)

CREDENTIALS = "credentials.enc"
CREDENTIALS_AAD = b"autodo/cloud-credentials/v1"
NOT_CONNECTED = "no cloud storage is connected; connect it under Settings, Cloud storage"
SKIP_NOTE = (
    "chose to go without cloud storage, acknowledging that the data is lost if this computer "
    "or its autodo volume is lost"
)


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
    of it as in STO-010 (STO-011, SHR-001, SHR-007). Raises only :class:`StorageError`."""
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
    """A cloud storage action that may not be done. The message is user-facing."""


@dataclass(frozen=True)
class PendingSignIn:
    driver: str
    by: str
    sign_in: SignIn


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
        self._digests: dict[str, str] = {}
        """Object name → sha256 of its content. Objects are content-addressed, so this never
        goes stale; it saves decrypting every object on every sync."""

    # ── state ───────────────────────────────────────────────────────────────
    @property
    def credentials_file(self) -> Path:
        return self.instance.paths.root / "cloud" / CREDENTIALS

    def settings(self) -> CloudSettings | None:
        return self.instance.settings.cloud

    def connected(self) -> bool:
        return self.settings() is not None and self.credentials_file.is_file()

    def driver(self) -> CloudDriver | None:
        found = self.settings()
        return None if found is None else self.drivers.get(found.driver)

    def label(self) -> str | None:
        driver = self.driver()
        return None if driver is None else driver.label

    def folder(self) -> str | None:
        driver = self.driver()
        if driver is None or not self.instance.unlocked:
            return None
        return driver.folder(self.instance.keys.vault_id)

    def choices(self) -> list[tuple[str, str]]:
        return [(name, d.label) for name, d in self.drivers.items()]

    # ── credentials, sealed with the vault (STO-014, STO-015) ───────────────
    def _seal(self, raw: bytes) -> None:
        _register(raw)
        nonce = secrets.token_bytes(12)
        blob = nonce + AESGCM(self.instance.keys.cloud).encrypt(nonce, raw, CREDENTIALS_AAD)
        write_atomic(self.credentials_file, blob)

    def credentials(self) -> bytes:
        """The sealed sign-in, to list or open another vault folder of the account (SHR-011)."""
        return self._unseal()

    def _unseal(self) -> bytes:
        try:
            blob = self.credentials_file.read_bytes()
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
            driver = self.driver()
            if driver is None or not self.connected():
                raise JobFailed(NOT_CONNECTED)
            try:
                self._backend = driver.open(self._unseal(), self.instance.keys.vault_id, self._seal)
            except SignInExpired as exc:
                raise JobFailed(f"{exc} (Settings, Cloud storage)") from None
            except StorageError as exc:
                raise JobFailed(str(exc)) from None
            return self._backend

    # ── connecting (STO-005, STO-006) ───────────────────────────────────────
    def start(self, driver_name: str, by: str) -> SignInPrompt:
        driver = self.drivers.get(driver_name)
        if driver is None:
            raise CloudRefused("choose Proton Drive or Google Drive")
        if self.connected():
            raise CloudRefused("cloud storage is already connected; disconnect it first")
        with self._lock:
            self.cancel()
            try:
                sign_in = driver.start_sign_in()
            except SignInFailed as exc:
                raise CloudRefused(str(exc)) from None
            self._pending = PendingSignIn(driver_name, by, sign_in)
            return sign_in.prompt

    def pending(self) -> PendingSignIn | None:
        return self._pending

    def cancel(self) -> None:
        with self._lock:
            pending, self._pending = self._pending, None
        if pending is not None:
            try:
                pending.sign_in.cancel()
            except Exception:
                log.exception("cancelling a cloud sign-in failed")

    def poll(self) -> bool:
        """``True`` once connected; ``False`` while waiting. Raises :class:`CloudRefused`."""
        with self._lock:
            pending = self._pending
            if pending is None:
                if self.connected():
                    return True
                raise CloudRefused("no sign-in is in progress; start again")
            try:
                signed = pending.sign_in.poll()
            except SignInFailed as exc:
                self._pending = None
                raise CloudRefused(str(exc)) from None
            if signed is None:
                return False
            self._pending = None
            self._connect(pending.driver, signed, pending.by)
            return True

    def connect_signed(self, driver_name: str, signed: SignedIn, by: str) -> None:
        """Connect with a sign-in made earlier in the setup wizard (SHR-001.e)."""
        self._connect(driver_name, signed, by)

    def _connect(self, driver_name: str, signed: SignedIn, by: str) -> None:
        driver = self.drivers[driver_name]
        try:
            backend = driver.open(signed.credentials, self.instance.keys.vault_id, self._seal)
            backend.put(generations.VAULT_HEADER, self.instance.vault.header_bytes())
        except StorageError as exc:
            raise CloudRefused(f"{driver.label} could not be used: {exc}") from None
        self._seal(signed.credentials)
        self.instance.set_cloud(CloudSettings(driver_name, signed.account))
        with self._lock:
            self._backend = backend
        self.instance.record(
            f"user:{by}",
            "setting",
            f"{by} connected {driver.label} ({signed.account}) as cloud storage",
        )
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

    def disconnect(self, by: str) -> None:
        label = self.label() or "cloud storage"
        with self._lock:
            self._backend = None
            self.credentials_file.unlink(missing_ok=True)
            self.instance.set_cloud(None)
        self.instance.sharing.forget()
        self.instance.record(
            f"user:{by}",
            "setting",
            f"{by} disconnected {label}; nothing in its folder was deleted",
        )

    def skip(self, by: str) -> None:
        self.instance.record(f"user:{by}", "setting", f"{by} {SKIP_NOTE}")

    def header_changed(self, header: bytes) -> None:
        """Keep the cloud ``vault.json`` equal to the live header (STO-007.c)."""
        if not self.connected():
            return
        self.backend().put(generations.VAULT_HEADER, header)

    # ── jobs ────────────────────────────────────────────────────────────────
    def work(self, job: str, interrupted: Callable[[], bool]) -> Callable[[], str]:
        if job == "sync":
            return lambda: self.sync(interrupted)
        return self.drill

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
            raise JobFailed(f"{exc} (Settings, Cloud storage)") from None
        except StorageError as exc:
            raise JobFailed(str(exc)) from None
        return (
            f"published generation {gen.seq}: {sum(manifest.row_counts.values())} rows, "
            f"{len(listed)} objects ({uploaded} uploaded), to {self.label()}"
        )

    def drill(self) -> str:
        """Download the newest generation and its objects and verify them (STO-011)."""
        instance = self.instance
        keys = instance.keys
        backend = self.backend()
        scratch = instance.paths.staging / f"drill-{secrets.token_hex(6)}"
        scratch.mkdir(mode=0o700, parents=True)
        try:
            try:
                names = backend.list()
                gen = generations.newest(names, instance.instance_id) or generations.newest(names)
                if gen is None:
                    raise JobFailed("cloud storage holds no complete generation to check yet")
                manifest = self._read_manifest(backend, gen)
                fetched = fetch_generation(backend, keys, gen, manifest, scratch)
            except SignInExpired as exc:
                raise JobFailed(f"{exc} (Settings, Cloud storage)") from None
            except StorageError as exc:
                raise JobFailed(str(exc)) from None
            if fetched.problems:
                raise JobFailed(
                    f"generation {gen.seq} does not verify: " + "; ".join(fetched.problems)
                )
            return (
                f"downloaded generation {gen.seq} from {self.label()} and verified it: "
                f"{sum(manifest.row_counts.values())} rows, {len(manifest.objects)} objects"
            )
        finally:
            shutil.rmtree(scratch, ignore_errors=True)
