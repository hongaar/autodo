"""The write lease on the cloud folder, the read-only view, handover, takeover and forks.

Spec platform/shared-data (SHR-002 to SHR-010), design D1 to D9 of change `cloud-sharing-lease`.
The rules are pure functions in :mod:`autodo.core.lease`; this service applies them to the cloud
folder through the storage port only (P6).

- Each instance keeps its lease state in ``instances/<id>/lease.json.enc`` in the cloud folder, and
  a sealed local copy in ``/state/cloud/lease.enc`` with the generation its database is based on.
- Manifests never change once written, so the ones read are kept, sealed, in
  ``/state/cloud/manifests.enc``: after a restart only new ones are fetched (SHR-015).
- :meth:`SharingService.tick` is one step of the lease loop: read every lease file and the newest
  generation of every instance, then claim, heartbeat, import, notice a handover or a fork. The
  runtime calls it every few seconds; tests call it directly.
- A reader shows the newest generation and refuses changes (SHR-004). The holder alone writes the
  database, the vault header, and registers instances that joined (SHR-001.b).
"""

from __future__ import annotations

import contextlib
import json
import logging
import secrets
import shutil
import threading
import time
from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from typing import TYPE_CHECKING, cast

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from autodo.adapters.state import write_atomic
from autodo.core import generations, lease, objects
from autodo.core.generations import GenerationId, Manifest
from autodo.core.jobs import JobFailed
from autodo.core.lease import LeaseRecord, State
from autodo.core.vault import HEADER_NAME
from autodo.ports.lease import SINGLE_INSTANCE_TEXT, Standing
from autodo.ports.storage import ObjectMissing, StorageBackend, StorageError

if TYPE_CHECKING:
    from autodo.instance import Instance

log = logging.getLogger(__name__)

LOCAL_FILE = "lease.enc"
LOCAL_AAD = b"autodo/lease-local/v1"
MANIFESTS_FILE = "manifests.enc"
MANIFESTS_AAD = b"autodo/manifests-local/v1"
LOOP_EVERY = 10.0
"""Seconds between turns of the lease loop in the runtime."""
HOLDER_TEXT = "this instance holds the write lease"


class Mode(StrEnum):
    UNKNOWN = "unknown"
    HOLDER = "holder"
    CLAIMING = "claiming"
    READER = "reader"
    FORKED = "forked"


class LeaseRefused(Exception):
    """A lease action that may not be done now. The message is user-facing."""


@dataclass(frozen=True)
class Base:
    """The generation this instance's database and local store match (SHR-007, design D2)."""

    vector: dict[str, int]
    content: str
    """The content digest of that generation (STO-008.b)."""
    objects: str
    """A digest of the object names it lists."""


@dataclass
class Local:
    """This instance's own lease state, sealed in ``/state`` (SHR-002.c)."""

    state: State
    claimed_at: datetime | None
    machine: str
    user: str = ""
    base: Base | None = None
    events: list[list[str]] = field(default_factory=list[list[str]])
    """Audit events to record once this instance holds the lease: actor, kind, code, facts as
    JSON, subject."""
    stopped_holding: bool = False
    """It released the lease only because it stopped; it may hold again on restart."""

    def to_json(self) -> str:
        base = self.base
        return json.dumps(
            {
                "state": self.state.value,
                "claimed_at": None if self.claimed_at is None else self.claimed_at.isoformat(),
                "machine": self.machine,
                "user": self.user,
                "base": None
                if base is None
                else {"vector": base.vector, "content": base.content, "objects": base.objects},
                "events": self.events,
                "stopped_holding": self.stopped_holding,
            }
        )

    @classmethod
    def from_json(cls, text: str) -> Local:
        data = cast(dict[str, object], json.loads(text))
        base = cast(dict[str, object] | None, data.get("base"))
        claimed = data.get("claimed_at")
        return cls(
            state=State(str(data["state"])),
            claimed_at=None if claimed is None else datetime.fromisoformat(str(claimed)),
            machine=str(data.get("machine", "")),
            user=str(data.get("user", "")),
            base=None
            if base is None
            else Base(
                {
                    str(k): int(cast(int, v))
                    for k, v in cast(dict[str, object], base["vector"]).items()
                },
                str(base["content"]),
                str(base["objects"]),
            ),
            events=[
                [str(x) for x in cast(list[object], e)]
                for e in cast(list[object], data.get("events", []))
            ],
            stopped_holding=bool(data.get("stopped_holding", False)),
        )


@dataclass(frozen=True)
class Branch:
    """One tip of a fork, as the `Cloud storage` page shows it (SHR-008)."""

    stem: str
    instance_id: str
    user: str
    machine: str
    created_at: datetime
    row_counts: dict[str, int]


@dataclass(frozen=True)
class SetAside:
    """A branch not picked, kept as a copy in its keeper's folder (SHR-008.b, SHR-008.c)."""

    stem: str
    keeper: str
    """The instance whose folder holds the copy; only it may delete it (P15)."""
    instance_id: str
    seq: int
    created_at: datetime
    row_counts: dict[str, int]

    @property
    def names(self) -> tuple[str, str]:
        return self.stem + generations.DB_SUFFIX, self.stem + generations.MANIFEST_SUFFIX


@dataclass
class Peer:
    """Another instance sharing the folder, for the `Cloud storage` page (SHR, STO-018)."""

    instance_id: str
    machine: str
    user: str
    state: State
    heartbeat: datetime
    live: bool
    this: bool


def set_aside_prefix(instance_id: str) -> str:
    return f"{generations.instance_prefix(instance_id)}{lease.SET_ASIDE}"


def _set_aside_stem(keeper: str, gen: GenerationId) -> str:
    return f"{set_aside_prefix(keeper)}{gen.instance_id}-{gen.seq:010d}"


class SharingService:
    """The write lease of an instance with cloud storage (ports.lease.Lease)."""

    def __init__(self, instance: Instance) -> None:
        self.instance = instance
        self.lock = threading.RLock()
        self.mode = Mode.UNKNOWN
        self.records: dict[str, LeaseRecord] = {}
        self.tips: dict[str, tuple[GenerationId, Manifest]] = {}
        """The newest complete generation of every instance in the folder."""
        self.heads: list[str] = []
        """The instances whose newest generation no other descends from (SHR-008)."""
        self.set_asides: list[SetAside] = []
        self.last_error: str | None = None
        self._manifests: dict[str, Manifest] | None = None
        """Manifests read so far by name, loaded from ``/state`` on first use (SHR-015)."""
        self._noted_requests: set[tuple[str, str]] = set()
        self._user = ""
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._stepped: datetime | None = None
        """When the latest step succeeded, or ``None`` after one that failed (SHR-003)."""

    # ── the Lease protocol (STO-003) ────────────────────────────────────────
    def holds_lease(self) -> bool:
        self.ensure_started()
        return self.mode is Mode.HOLDER

    def holds_lease_if_known(self) -> bool | None:
        """Whether this instance holds the lease, or ``None`` before the first lease step is in:
        for what may show later rather than wait for that step, a trip to the cloud folder."""
        return None if self.mode is Mode.UNKNOWN else self.mode is Mode.HOLDER

    def standing(self) -> Standing:
        self.ensure_started()
        if self.mode is Mode.HOLDER:
            return Standing("holder")
        if self.mode is Mode.CLAIMING:
            return Standing("claiming")
        if self.mode is Mode.FORKED:
            return Standing("forked")
        holder = self.holder()
        if holder is None:
            return Standing("reader")
        return Standing("reader_of", holder.user, holder.machine, holder.heartbeat)

    def describe(self) -> str:
        self.ensure_started()
        if self.mode is Mode.HOLDER:
            return HOLDER_TEXT
        if self.mode is Mode.CLAIMING:
            return "this instance is claiming the write lease; it is read-only until it holds it"
        if self.mode is Mode.FORKED:
            return (
                "two diverging branches were found; this instance is read-only until one is picked"
            )
        holder = self.holder()
        if holder is None:
            return "this instance is read-only; nobody holds the write lease"
        return (
            f"this instance is read-only while {holder.user or 'someone'} makes changes on "
            f"{holder.machine}, last heartbeat {_when(holder.heartbeat)}"
        )

    # ── state ───────────────────────────────────────────────────────────────
    @property
    def me(self) -> str:
        return self.instance.instance_id

    @property
    def _local_file(self) -> Path:
        return self.instance.paths.root / "cloud" / LOCAL_FILE

    @property
    def _manifests_file(self) -> Path:
        return self.instance.paths.root / "cloud" / MANIFESTS_FILE

    def _known(self) -> dict[str, Manifest]:
        """The manifests read before, from memory or from their sealed copy in ``/state``."""
        if self._manifests is not None:
            return self._manifests
        found: dict[str, Manifest] = {}
        try:
            blob = self._manifests_file.read_bytes()
            text = AESGCM(self.instance.keys.cloud).decrypt(blob[:12], blob[12:], MANIFESTS_AAD)
            data = cast(dict[str, str], json.loads(text.decode()))
            found = {name: Manifest.from_json(body) for name, body in data.items()}
        except FileNotFoundError:
            pass
        except (InvalidTag, ValueError, KeyError, TypeError, AttributeError):
            log.warning("the kept manifests can't be read; fetching them again")
        self._manifests = found
        return found

    def _keep_manifests(self) -> None:
        known = self._known()
        text = json.dumps({name: m.to_json() for name, m in sorted(known.items())})
        nonce = secrets.token_bytes(12)
        blob = nonce + AESGCM(self.instance.keys.cloud).encrypt(nonce, text.encode(), MANIFESTS_AAD)
        write_atomic(self._manifests_file, blob)

    def local(self) -> Local | None:
        try:
            blob = self._local_file.read_bytes()
        except FileNotFoundError:
            return None
        try:
            text = AESGCM(self.instance.keys.cloud).decrypt(blob[:12], blob[12:], LOCAL_AAD)
        except InvalidTag:
            log.warning("the local lease state can't be read; starting afresh")
            return None
        return Local.from_json(text.decode())

    def save_local(self, local: Local) -> None:
        nonce = secrets.token_bytes(12)
        blob = nonce + AESGCM(self.instance.keys.cloud).encrypt(
            nonce, local.to_json().encode(), LOCAL_AAD
        )
        write_atomic(self._local_file, blob)

    def forget(self) -> None:
        """Drop the local lease state, after a disconnect or a replacement (SHR-011)."""
        with self.lock:
            self._local_file.unlink(missing_ok=True)
            self._manifests_file.unlink(missing_ok=True)
            self.mode = Mode.UNKNOWN
            self.records = {}
            self.tips = {}
            self.heads = []
            self.set_asides = []
            self._manifests = None

    def base(self) -> Base | None:
        local = self.local()
        return None if local is None else local.base

    def machine(self) -> str | None:
        local = self.local() if self.instance.unlocked else None
        return None if local is None or not local.machine else local.machine

    def note_user(self, name: str) -> None:
        self._user = name

    def holder(self) -> LeaseRecord | None:
        return lease.holder(self.records.values(), self.instance.clock())

    def newest(self) -> tuple[datetime, str] | None:
        """When the newest generation in the folder was made, and on which machine (STO-012.c)."""
        if not self.heads:
            return None
        gen, manifest = self.tips[self.heads[0]]
        record = self.records.get(gen.instance_id)
        return manifest.created_at, record.machine if record is not None else gen.instance_id

    def peers(self) -> list[Peer]:
        now = self.instance.clock()
        return [
            Peer(
                r.instance_id,
                r.machine,
                r.user,
                r.state,
                r.heartbeat,
                lease.live(r, now),
                r.instance_id == self.me,
            )
            for r in sorted(self.records.values(), key=lambda r: r.machine)
        ]

    def handover_request(self) -> LeaseRecord | None:
        """A reader's pending request for the lease, shown on the holder (SHR-005)."""
        if self.mode is not Mode.HOLDER:
            return None
        now = self.instance.clock()
        pending = [
            r for r in self.records.values() if r.instance_id != self.me and r.handover_pending(now)
        ]
        return min(pending, key=lambda r: r.handover_requested_at or now) if pending else None

    def requested(self) -> bool:
        """Whether this reader has a pending handover request."""
        mine = self.records.get(self.me)
        return mine is not None and mine.handover_pending(self.instance.clock())

    def request_lapsed(self) -> bool:
        mine = self.records.get(self.me)
        return (
            mine is not None
            and mine.handover_requested_at is not None
            and not mine.handover_pending(self.instance.clock())
        )

    def stale_holder(self) -> LeaseRecord | None:
        holder = self.holder()
        if holder is None or holder.instance_id == self.me:
            return None
        return None if lease.live(holder, self.instance.clock()) else holder

    def branches(self) -> list[Branch]:
        if len(self.heads) < 2:
            return []
        result: list[Branch] = []
        for instance_id in self.heads:
            gen, manifest = self.tips[instance_id]
            record = self.records.get(instance_id)
            result.append(
                Branch(
                    gen.stem,
                    instance_id,
                    record.user if record is not None else "",
                    record.machine if record is not None else instance_id,
                    manifest.created_at,
                    manifest.row_counts,
                )
            )
        return result

    def banner(self) -> str | None:
        """The read-only banner on every page of a reader (SHR-004)."""
        if self.mode is Mode.HOLDER or not self.instance.cloud.connected():
            return None
        if self.mode is Mode.FORKED:
            return (
                "Read-only: two diverging branches of the data were found. "
                "Pick one on the Cloud storage page."
            )
        if self.mode is Mode.CLAIMING:
            return "Read-only: this computer is taking the write lease. This takes half a minute."
        holder = self.holder()
        if holder is None:
            return (
                "Read-only: nobody is making changes. Request the lease on the Cloud storage page."
            )
        since = holder.claimed_at or holder.heartbeat
        return (
            f"Read-only: {holder.user or 'someone'} is making changes on {holder.machine} "
            f"since {_when(since)}, last seen {_when(holder.heartbeat)}"
        )

    def refusal(self) -> str:
        """Why a change is refused on this instance (SHR-004.b)."""
        holder = self.holder()
        if self.mode is Mode.FORKED:
            return "two diverging branches were found; pick one on the Cloud storage page first"
        if holder is not None and holder.instance_id != self.me:
            return (
                f"this computer is read-only while {holder.user or 'someone'} makes changes on "
                f"{holder.machine}; request the write lease on the Cloud storage page"
            )
        return "this computer is read-only until it holds the write lease"

    # ── the loop ────────────────────────────────────────────────────────────
    def start(self) -> None:
        """Run :meth:`turn` every few seconds in a daemon thread (the runtime does this)."""
        with self.lock:
            if self._thread is not None and self._thread.is_alive():
                return
            self._stop.clear()
            self._thread = threading.Thread(target=self._loop, name="autodo-lease", daemon=True)
            self._thread.start()

    def _loop(self) -> None:
        while not self._stop.wait(LOOP_EVERY):
            self.turn()

    def turn(self) -> None:
        """One turn of the loop: a step, unless this holder is alone and stepped a moment ago
        (SHR-016.a)."""
        if not (self.instance.unlocked and self.instance.cloud.connected()):
            return
        others = [r for r in list(self.records.values()) if r.instance_id != self.me]
        if self.mode is Mode.HOLDER and not lease.step_due(
            others, self._stepped, self.instance.clock()
        ):
            return
        try:
            self.tick()
        except Exception:
            log.exception("the lease loop step failed")

    def stop_loop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=30)
        self._thread = None

    def stop(self) -> None:
        """Stop the loop; a holder publishes and releases first (SHR-003)."""
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=30)
        if self.mode is Mode.HOLDER and self.instance.unlocked and self.instance.cloud.connected():
            try:
                self.release("", stopping=True)
            except Exception:
                log.exception("the write lease could not be released at shutdown")

    def ensure_started(self) -> None:
        if self.mode is not Mode.UNKNOWN:
            return
        if not (self.instance.unlocked and self.instance.cloud.connected()):
            return
        with self.lock:
            if self.mode is not Mode.UNKNOWN:
                return  # another thread's first step found it while this one waited
            started = time.monotonic()
            try:
                self.tick()
                log.info("the first lease step took %.1f s", time.monotonic() - started)
            except (StorageError, JobFailed) as exc:
                self.last_error = str(exc)
                local = self.local()
                # Offline: a holder keeps working (ADR 0007), anyone else stays read-only (D5).
                # An instance without lease state has never shared its folder, so it holds as
                # before.
                holding = local is None or local.state is State.HELD
                self.mode = Mode.HOLDER if holding else Mode.READER

    def tick(self) -> None:
        """One step of the lease loop (SHR-002 to SHR-008)."""
        instance = self.instance
        with self.lock:
            self._stepped = None  # until this step succeeds
            now = instance.clock()
            backend = instance.cloud.backend()
            try:
                names = backend.list()
                self._scan(backend, names)
            except StorageError as exc:
                raise JobFailed(str(exc)) from None
            self.last_error = None
            local = self.local()
            others = [r for r in self.records.values() if r.instance_id != self.me]
            if local is None:
                local = self._first(others)
            if local.state is State.HELD:
                self._as_holder(backend, local, others, now)
            elif local.state is State.CLAIMING:
                self._as_claimer(backend, local, others, now)
            else:
                self._as_reader(backend, local, others, now)
            self._stepped = now

    def _scan(self, backend: StorageBackend, names: list[str]) -> None:
        """Read every lease file, and the manifests of each instance's newest generation and of
        every set-aside branch. Manifests read before are not fetched again (SHR-015)."""
        keys = self.instance.keys
        listed = set(names)
        lease_files = {n: owner for n in names if (owner := lease.instance_of(n)) is not None}
        newest: dict[str, GenerationId] = {}
        for gen in generations.complete(names):
            current = newest.get(gen.instance_id)
            if current is None or gen.seq > current.seq:
                newest[gen.instance_id] = gen
        asides = [
            name
            for name in names
            if lease.SET_ASIDE in name
            and name.endswith(generations.MANIFEST_SUFFIX)
            and name[: -len(generations.MANIFEST_SUFFIX)] + generations.DB_SUFFIX in listed
        ]
        known = self._known()
        wanted = [g.manifest for g in newest.values()] + asides
        fetched = _fetch(backend, [*lease_files, *(n for n in wanted if n not in known)])
        changed = False
        for name in [n for n in known if n not in listed]:
            del known[name]  # removed from the folder: it never comes back under that name
            changed = True
        for name in wanted:
            if name in known or name not in fetched:
                continue
            try:
                known[name] = Manifest.from_json(
                    objects.decrypt(keys, name, fetched[name]).decode()
                )
                changed = True
            except (InvalidTag, ValueError, KeyError):
                log.warning("the manifest %s can't be read", name)
        if changed:
            self._keep_manifests()
        records: dict[str, LeaseRecord] = {}
        for name, owner in lease_files.items():
            try:
                text = objects.decrypt(keys, name, fetched[name]).decode()
                records[owner] = LeaseRecord.from_json(text)
            except (KeyError, InvalidTag, ValueError):
                log.warning("the lease file of %s can't be read", owner, exc_info=True)
        self.records = records
        tips: dict[str, tuple[GenerationId, Manifest]] = {}
        for instance_id, gen in newest.items():
            manifest = known.get(gen.manifest)
            if manifest is None:
                raise JobFailed(f"the manifest {gen.manifest} can't be read")
            tips[instance_id] = (gen, manifest)
        self.tips = tips
        self.heads = lease.heads({i: m.vector for i, (_, m) in tips.items()})
        found: list[SetAside] = []
        for name in asides:
            manifest = known.get(name)
            if manifest is None:
                continue
            found.append(
                SetAside(
                    name[: -len(generations.MANIFEST_SUFFIX)],
                    name.split("/")[1],
                    manifest.instance_id,
                    manifest.seq,
                    manifest.created_at,
                    manifest.row_counts,
                )
            )
        self.set_asides = found

    def _manifest(self, backend: StorageBackend, name: str) -> Manifest:
        known = self._known()
        found = known.get(name)
        if found is None:
            try:
                blob = backend.get(name)
                found = Manifest.from_json(objects.decrypt(self.instance.keys, name, blob).decode())
            except (ObjectMissing, InvalidTag, ValueError, KeyError):
                raise JobFailed(f"the manifest {name} can't be read") from None
            known[name] = found
            self._keep_manifests()
        return found

    def _first(self, others: list[LeaseRecord]) -> Local:
        """The first step on a folder: alone, the instance holds it at once (it connected, or it
        held the lease before leases existed); otherwise it joins as a reader (design D5)."""
        now = self.instance.clock()
        mine = self.tips.get(self.me)
        base = None
        if mine is not None:
            _gen, manifest = mine
            base = Base(manifest.vector, manifest.content_sha256, _names(manifest.objects))
        alone = not others and all(i == self.me for i in self.heads)
        local = Local(
            State.HELD if alone else State.READING,
            now if alone else None,
            self._machine_name(),
            self._user,
            base,
        )
        self.save_local(local)
        return local

    def _machine_name(self) -> str:
        try:
            with self.instance.store.session() as session:
                name = session.instance_name(self.me)
        except Exception:
            name = None
        local = self.local()
        return name or (local.machine if local is not None and local.machine else self.me)

    def _record(self, local: Local, state: State, now: datetime, **changes: object) -> LeaseRecord:
        old = self.records.get(self.me)
        record = LeaseRecord(
            instance_id=self.me,
            state=state,
            heartbeat=now,
            user=self._user or local.user or (old.user if old else ""),
            machine=self._machine_name(),
            claimed_at=local.claimed_at,
            handover_requested_at=old.handover_requested_at if old else None,
            handover_by=old.handover_by if old else None,
        )
        return replace(record, **changes)  # type: ignore[arg-type]

    def _write(self, record: LeaseRecord) -> None:
        name = lease.lease_file(self.me)
        backend = self.instance.cloud.backend()
        try:
            backend.put(name, objects.encrypt(self.instance.keys, name, record.to_json().encode()))
        except StorageError as exc:
            raise JobFailed(str(exc)) from None
        self.records[self.me] = record

    def _beat(self, local: Local, state: State, now: datetime, force: bool = False) -> None:
        mine = self.records.get(self.me)
        if (
            force
            or mine is None
            or mine.state is not state
            or now - mine.heartbeat >= lease.HEARTBEAT
            or (self._user and mine.user != self._user)
        ):
            self._write(self._record(local, state, now))

    # ── holder ──────────────────────────────────────────────────────────────
    def _as_holder(
        self, backend: StorageBackend, local: Local, others: list[LeaseRecord], now: datetime
    ) -> None:
        mine = LeaseRecord(self.me, State.HELD, now, "", "", local.claimed_at)
        winner = lease.taken_over(mine, others)
        if winner is not None:
            self._lost(local, winner, now)
            return
        if len(self.heads) > 1:
            self.mode = Mode.FORKED
            self._beat(local, State.HELD, now)
            return
        if local.stopped_holding:
            local.stopped_holding = False
            self.save_local(local)
        self.mode = Mode.HOLDER
        self._beat(local, State.HELD, now)
        self._flush(local)
        self._register(others)
        self._note_requests(others, now)

    def _lost(self, local: Local, winner: LeaseRecord, now: datetime) -> None:
        """Another instance took the lease over while this one could not see the folder. Changes
        made since are published as a branch, which every instance then sees as a fork
        (SHR-008.a); without changes this instance simply becomes a reader."""
        if self.dirty(local):
            self.instance.cloud.publish(force=True)
            names = self.instance.cloud.backend().list()
            self._scan(self.instance.cloud.backend(), names)
            local = self.local() or local
        local.state = State.READING
        self.save_local(local)
        self._write(self._record(local, State.READING, now))
        self.mode = Mode.FORKED if len(self.heads) > 1 else Mode.READER
        log.info("the write lease was taken over by %s", winner.machine)

    def dirty(self, local: Local) -> bool:
        """Whether this instance's data differs from the generation it is based on."""
        from autodo.adapters.sqlite.backup_copy import content_digest, copy_database

        instance = self.instance
        if local.base is None:
            return True
        staging = instance.paths.staging / f"dirty-{secrets.token_hex(6)}"
        staging.mkdir(mode=0o700, parents=True)
        try:
            copy = staging / "autodo.db"
            copy_database(instance.paths.db, copy, instance.keys.db)
            digest = content_digest(copy, instance.keys.db)
        finally:
            shutil.rmtree(staging, ignore_errors=True)
        names = _names(instance.backend.list(objects.PREFIX))
        return digest != local.base.content or names != local.base.objects

    def _flush(self, local: Local) -> None:
        if not local.events:
            return
        for actor, kind, code, facts, subject in local.events:
            self.instance.record(actor, kind, code, json.loads(facts), subject or None)
        local.events = []
        self.save_local(local)

    def _register(self, others: list[LeaseRecord]) -> None:
        """Instances that joined are added to the data by the holder (SHR-001.b, SHR-009)."""
        instance = self.instance
        for record in others:
            with instance.store.session() as session:
                if session.instance_name(record.instance_id) is not None:
                    continue
                by = instance.attribution(f"user:{record.user}" if record.user else "system")
                session.add_instance(record.instance_id, record.machine, by)
                session.add_event(
                    by,
                    "instance-joined",
                    "computer.joined",
                    {"machine": record.machine, "user": record.user or None},
                    record.user or None,
                )

    def _note_requests(self, others: list[LeaseRecord], now: datetime) -> None:
        for record in others:
            if not record.handover_pending(now) or record.handover_requested_at is None:
                continue
            key = (record.instance_id, record.handover_requested_at.isoformat())
            if key in self._noted_requests:
                continue
            self._noted_requests.add(key)
            who = record.handover_by or record.user or "someone"
            self.instance.record(
                f"user:{who}",
                "lease-requested",
                "lease.requested",
                {"machine": record.machine},
                who,
            )

    # ── claimer ─────────────────────────────────────────────────────────────
    def _as_claimer(
        self, backend: StorageBackend, local: Local, others: list[LeaseRecord], now: datetime
    ) -> None:
        assert local.claimed_at is not None  # noqa: S101 - a claim has a time
        mine = LeaseRecord(self.me, State.CLAIMING, now, "", "", local.claimed_at)
        if not lease.settled(mine, now):
            self.mode = Mode.CLAIMING
            self._beat(local, State.CLAIMING, now)
            return
        if not lease.wins(mine, others, now):
            local.state = State.READING
            local.claimed_at = None
            local.events = []
            self.save_local(local)
            self._write(self._record(local, State.READING, now, claimed_at=None))
            self.mode = Mode.READER
            return
        if len(self.heads) > 1:
            self.mode = Mode.FORKED
            return
        self._catch_up(backend, local)
        local = self.local() or local
        local.state = State.HELD
        self.save_local(local)
        self._write(
            self._record(local, State.HELD, now, handover_requested_at=None, handover_by=None)
        )
        self.mode = Mode.HOLDER
        self._flush(local)
        self._register(others)

    def _catch_up(self, backend: StorageBackend, local: Local) -> None:
        """Import the newest generation before allowing changes (SHR-007)."""
        if not self.heads:
            return
        gen, manifest = self.tips[self.heads[0]]
        base = local.base
        if base is not None and dict(base.vector) == manifest.vector:
            return
        if base is None or lease.descends(manifest.vector, base.vector):
            self._import(backend, gen, manifest)

    # ── reader ──────────────────────────────────────────────────────────────
    def _as_reader(
        self, backend: StorageBackend, local: Local, others: list[LeaseRecord], now: datetime
    ) -> None:
        if len(self.heads) > 1:
            self.mode = Mode.FORKED
            self._beat(local, State.READING, now)
            return
        holder = lease.holder(others, now)
        if local.stopped_holding and self._may_resume(local, others, now):
            local.state = State.HELD
            local.stopped_holding = False
            self.save_local(local)
            self._as_holder(backend, local, others, now)
            return
        self.mode = Mode.READER
        self._catch_up(backend, local)
        local = self.local() or local
        mine = self.records.get(self.me)
        if (
            mine is not None
            and mine.handover_pending(now)
            and (holder is None or holder.state is not State.HELD)
        ):
            self.claim(note=None)
            return
        self._beat(local, State.READING, now)

    def _may_resume(self, local: Local, others: list[LeaseRecord], now: datetime) -> bool:
        """A holder that stopped holds again without a claim when nobody claimed since and the
        newest generation is its own (SHR-002.c)."""
        since = local.claimed_at
        for other in others:
            if other.claimed_at is not None and (since is None or other.claimed_at > since):
                return False
            if lease.live(other, now) and other.state in (State.HELD, State.CLAIMING):
                return False
        return not self.heads or self.heads == [self.me]

    def refresh(self) -> str:
        """The reader's `sync`: import a newer generation if there is one (STO-008.d)."""
        with self.lock:
            before = self.base()
            self.tick()
            after = self.base()
            if self.mode is Mode.FORKED:
                return "two diverging branches were found; nothing was imported"
            if self.mode is Mode.CLAIMING:
                return "claiming the write lease; nothing to publish yet"
            if self.mode is Mode.HOLDER:
                return self.instance.cloud.publish()
            if after is not None and (before is None or before.vector != after.vector):
                seq = self._head_seq()
                return f"imported generation {seq} from {self._head_machine()}"
            return "this computer is read-only and already shows the newest generation"

    def _head_seq(self) -> int:
        return self.tips[self.heads[0]][0].seq if self.heads else 0

    def _head_machine(self) -> str:
        if not self.heads:
            return "cloud storage"
        record = self.records.get(self.heads[0])
        return record.machine if record is not None else self.heads[0]

    # ── importing (SHR-004, SHR-007) ────────────────────────────────────────
    def _import(self, backend: StorageBackend, gen: GenerationId, manifest: Manifest) -> None:
        from autodo.cloud import fetch_generation

        instance = self.instance
        local_store = instance.backend
        scratch = instance.paths.staging / f"import-{secrets.token_hex(6)}"
        scratch.mkdir(mode=0o700, parents=True)
        try:
            try:
                fetched = fetch_generation(
                    backend,
                    instance.keys,
                    gen,
                    manifest,
                    scratch,
                    have=lambda name: local_store.stat(name) is not None,
                )
                header = backend.get(generations.VAULT_HEADER)
            except StorageError as exc:
                raise JobFailed(str(exc)) from None
            if fetched.problems:
                raise JobFailed(
                    f"generation {gen.seq} does not verify: " + "; ".join(fetched.problems)
                )
            for name, path in fetched.objects.items():
                local_store.put(name, path.read_bytes())
            if local_store.get(HEADER_NAME) != header:
                local_store.put(HEADER_NAME, header)
            instance.replace_database(fetched.database)
        finally:
            shutil.rmtree(scratch, ignore_errors=True)
        local = self.local()
        if local is not None:
            local.base = Base(manifest.vector, manifest.content_sha256, _names(manifest.objects))
            self.save_local(local)

    def published(self, manifest: Manifest, content: str, names: str) -> None:
        """The holder published (or confirmed) ``manifest``; its data now matches it."""
        local = self.local()
        if local is None:
            return
        local.base = Base(manifest.vector, content, names)
        self.save_local(local)

    def listed_elsewhere(self, backend: StorageBackend, names: Iterable[str]) -> set[str]:
        """Objects other instances' newest generations and every set-aside branch list; the
        holder's cleanup keeps them (STO-009.b)."""
        names = list(names)
        self._scan(backend, names)
        listed: set[str] = set()
        for instance_id, (_, manifest) in self.tips.items():
            if instance_id != self.me:
                listed.update(manifest.objects)
        for aside in self.set_asides:
            listed.update(self._manifest(backend, aside.names[1]).objects)
        return listed

    # ── actions ─────────────────────────────────────────────────────────────
    def claim(self, note: list[str] | None) -> None:
        """Store a claim; :meth:`tick` takes the lease once the settle window has passed."""
        with self.lock:
            now = self.instance.clock()
            local = self.local() or Local(State.READING, None, self._machine_name(), self._user)
            local.state = State.CLAIMING
            local.claimed_at = now
            local.stopped_holding = False
            if note is not None:
                local.events.append(note)
            self.save_local(local)
            self._write(
                self._record(
                    local, State.CLAIMING, now, handover_requested_at=None, handover_by=None
                )
            )
            self.mode = Mode.CLAIMING

    def release(self, by: str, stopping: bool = False) -> None:
        """Publish if anything changed, then store ``reading`` (SHR-003.b)."""
        with self.lock:
            if self.mode is not Mode.HOLDER:
                raise LeaseRefused("this computer does not hold the write lease")
            self.instance.cloud.publish()
            if by:
                self.instance.record(f"user:{by}", "lease-released", "lease.released", subject=by)
            local = self.local()
            assert local is not None  # noqa: S101 - a holder has local state
            local.state = State.READING
            local.stopped_holding = stopping
            self.save_local(local)
            now = self.instance.clock()
            self._write(self._record(local, State.READING, now))
            self.mode = Mode.READER

    def request_handover(self, by: str) -> None:
        """Ask the holder for the lease (SHR-005)."""
        with self.lock:
            if self.mode is not Mode.READER:
                raise LeaseRefused("only a read-only computer can ask for the write lease")
            now = self.instance.clock()
            local = self.local() or Local(State.READING, None, self._machine_name(), by)
            self.note_user(by)
            self._write(
                self._record(local, State.READING, now, handover_requested_at=now, handover_by=by)
            )

    def withdraw_request(self) -> None:
        with self.lock:
            local = self.local()
            if local is None:
                return
            self._write(
                self._record(
                    local,
                    State.READING,
                    self.instance.clock(),
                    handover_requested_at=None,
                    handover_by=None,
                )
            )

    def hand_over(self, by: str) -> None:
        """Release so the requesting reader can take the lease (SHR-005.a)."""
        with self.lock:
            request = self.handover_request()
            if request is None:
                raise LeaseRefused("nobody is asking for the write lease")
            who = request.handover_by or request.user or "someone"
            self.instance.record(
                f"user:{by}",
                "lease-handed-over",
                "lease.handed_over",
                {"name": who, "machine": request.machine},
                who,
            )
            self.release("")

    def take_over(self, by: str) -> None:
        """Claim a lease whose holder's heartbeat is stale (SHR-006)."""
        with self.lock:
            stale = self.stale_holder()
            if stale is None:
                raise LeaseRefused(
                    "the write lease is held by a computer that is still active; "
                    "ask for a handover instead"
                )
            self.note_user(by)
            self.claim(
                [
                    f"user:{by}",
                    "lease-taken-over",
                    "lease.taken_over",
                    json.dumps(
                        {
                            "name": stale.user or None,
                            "machine": stale.machine,
                            "seen": stale.heartbeat.isoformat(),
                        }
                    ),
                    by,
                ]
            )

    def resolve(self, by: str, stem: str) -> None:
        """Pick one branch of a fork; keep the others as set-aside copies (SHR-008.b)."""
        instance = self.instance
        with self.lock:
            backend = instance.cloud.backend()
            self._scan(backend, backend.list())
            if len(self.heads) < 2:
                raise LeaseRefused("there is no fork to resolve")
            picked = next((i for i in self.heads if self.tips[i][0].stem == stem), None)
            if picked is None:
                raise LeaseRefused("that branch is not one of the diverging branches")
            gen, manifest = self.tips[picked]
            now = instance.clock()
            local = self.local() or Local(State.READING, None, self._machine_name(), by)
            if local.base is None or dict(local.base.vector) != manifest.vector:
                self._import(backend, gen, manifest)
                local = self.local() or local
            others = [self.tips[i] for i in self.heads if i != picked]
            for other_gen, other_manifest in others:
                self._set_aside(backend, other_gen, other_manifest)
            local.state = State.HELD
            local.claimed_at = now
            local.stopped_holding = False
            self.save_local(local)
            self._write(
                self._record(local, State.HELD, now, handover_requested_at=None, handover_by=None)
            )
            self.mode = Mode.HOLDER
            record = self.records.get(picked)
            machine = record.machine if record is not None else picked
            put_aside = ", ".join(
                (
                    self.records[g.instance_id].machine
                    if g.instance_id in self.records
                    else g.instance_id
                )
                for g, _ in others
            )
            instance.record(
                f"user:{by}",
                "fork-resolved",
                "fork.resolved",
                {"machine": machine, "others": put_aside},
                by,
            )
            self._flush(local)
            instance.cloud.publish(
                force=True, descends_from=lease.merged(*(m.vector for _, m in self.tips.values()))
            )
            self._scan(backend, backend.list())

    def _set_aside(self, backend: StorageBackend, gen: GenerationId, manifest: Manifest) -> None:
        keys = self.instance.keys
        stem = _set_aside_stem(self.me, gen)
        for source, target in zip(
            gen.names(),
            (stem + generations.DB_SUFFIX, stem + generations.MANIFEST_SUFFIX),
            strict=True,
        ):
            content = objects.decrypt(keys, source, backend.get(source))
            backend.put(target, objects.encrypt(keys, target, content))

    def delete_set_aside(self, by: str, stem: str) -> None:
        """Delete a set-aside branch and the objects only it lists (SHR-008.c)."""
        instance = self.instance
        with self.lock:
            backend = instance.cloud.backend()
            names = backend.list()
            self._scan(backend, names)
            found = next((a for a in self.set_asides if a.stem == stem), None)
            if found is None:
                raise LeaseRefused("that set-aside branch no longer exists")
            if found.keeper != self.me:
                record = self.records.get(found.keeper)
                where = record.machine if record is not None else found.keeper
                raise LeaseRefused(f"that branch is kept by {where}; delete it there")
            listed = set(self._manifest(backend, found.names[1]).objects)
            for name in found.names:
                with contextlib.suppress(ObjectMissing):
                    backend.delete(name)
            if self._known().pop(found.names[1], None) is not None:
                self._keep_manifests()
            names = backend.list()
            keep = self.listed_elsewhere(backend, names)
            if self.me in self.tips:
                keep.update(self.tips[self.me][1].objects)
            keep.update(instance.backend.list(objects.PREFIX))
            for name in sorted(listed - keep):
                with contextlib.suppress(ObjectMissing):
                    backend.delete(name)
            if self.mode is Mode.HOLDER:
                instance.record(
                    f"user:{by}",
                    "set-aside-deleted",
                    "set_aside.deleted",
                    {"generation": found.seq},
                    by,
                )


def _names(listed: Iterable[str]) -> str:
    from autodo.cloud import names_digest

    return names_digest(listed)


def _when(at: datetime) -> str:
    return at.strftime("%Y-%m-%d %H:%M UTC")


def _fetch(backend: StorageBackend, names: list[str]) -> dict[str, bytes]:
    """The content of ``names``, leaving out the ones gone meanwhile."""
    found: dict[str, bytes] = {}
    for name in names:
        with contextlib.suppress(ObjectMissing):
            found[name] = backend.get(name)
    return found


__all__ = ["SINGLE_INSTANCE_TEXT", "Branch", "LeaseRefused", "Mode", "SharingService"]
