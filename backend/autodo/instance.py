"""The composition root of one instance: vault, storage, database, sessions and jobs.

An instance is *unclaimed* until the setup wizard has written ``instance.json`` and the vault
header (CTR-008). After every start it is *locked* until a user logs in or the recovery key is
used (VLT-002). Only then can the database be opened, so nothing reads or writes it before.
"""

from __future__ import annotations

import logging
import os
import threading
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Any, overload

from autodo import running_version
from autodo.adapters.locks import job_lock
from autodo.adapters.sqlite.store import SqliteStore
from autodo.adapters.state import (
    CloudSettings,
    InstanceSettings,
    Lockout,
    StatePaths,
    load_settings,
    save_settings,
)
from autodo.adapters.storage.local_dir import DRIVER as LOCAL_DIR
from autodo.adapters.storage.local_dir import LocalDir
from autodo.adapters.update_note import UpdateNote
from autodo.core import auth
from autodo.core.jobs import INTERRUPTED, JobFailed, JobOutcome, JobRunner
from autodo.core.scheduler import (
    BANK_INTERVAL,
    BANK_JOB,
    DEADLINES_JOB,
    FX_INTERVAL,
    FX_JOB,
    INBOX_INTERVAL,
    INBOX_JOB,
    INTERVALS,
    PAPER_COPY_INTERVAL,
    PAPER_COPY_JOB,
    PAPER_COPY_SERVICE_INTERVAL,
    RELEASE_INTERVAL,
    RELEASE_JOB,
    SEARCH_EMBED_INTERVAL,
    SEARCH_EMBED_JOB,
    SEARCH_REINDEX_JOB,
    SWEEP_JOB,
    SYNC_JOB,
)
from autodo.core.vault import DEFAULT_KDF, Header, KdfParams, Keys, Vault, WrongSecret
from autodo.notices import TOPICS, Notices, job_topics
from autodo.ports.cloud import CloudDriver
from autodo.ports.jobs import JobHistory
from autodo.ports.lease import Lease, PermanentLease
from autodo.ports.storage import StorageBackend
from autodo.ports.store import Attribution, Facts, UserRecord
from autodo.sessions import Sessions

if TYPE_CHECKING:
    import httpx2

    from autodo.archive import ArchiveService
    from autodo.assistant import AssistantService
    from autodo.banks import BankService
    from autodo.briefing import BriefingService
    from autodo.calendar_feed import CalendarService
    from autodo.categories import CategoryService
    from autodo.chat import ChatService
    from autodo.cloud import CloudService
    from autodo.core.scopes.modules import Module
    from autodo.deadlines import DeadlineService
    from autodo.events import EventService
    from autodo.find import FindService
    from autodo.fx_rates import FxRateService
    from autodo.id_papers import IdPaperService
    from autodo.inbox import InboxService
    from autodo.ledger import LedgerService
    from autodo.llm import LlmService
    from autodo.mail import MailService
    from autodo.net_worth import NetWorthService
    from autodo.paper_copy import PaperCopyService
    from autodo.passkeys import PasskeyService
    from autodo.phones import PhoneService
    from autodo.ports.fx_rates import RateSource
    from autodo.ports.llm import ProviderFactory
    from autodo.ports.mail import MailSource
    from autodo.ports.names import NameFinder
    from autodo.ports.ocr import OcrEngine
    from autodo.ports.releases import ReleaseFeed
    from autodo.ports.text import TextExtractor
    from autodo.profile import ProfileService
    from autodo.reconciliation import ReconciliationService
    from autodo.release_check import ReleaseCheckService
    from autodo.scopes import ScopeService
    from autodo.search import SearchService
    from autodo.settings import SettingStore
    from autodo.sharing import SharingService
    from autodo.subjects import SubjectService
    from autodo.subscriptions import SubscriptionService
    from autodo.today import TodayService
    from autodo.todos import TodoService
    from autodo.tuning import TuningService
    from autodo.vat import VatService
    from autodo.warranties import WarrantyService

log = logging.getLogger(__name__)


def dev_loop() -> bool:
    """Whether this is the dev stack (``AUTODO_DEV_RELOAD=1``, DEV-002), where the database keeps
    its rows across schema edits (DEV-007)."""
    return os.environ.get("AUTODO_DEV_RELOAD") == "1"


class service[T]:
    """A service built once per instance, also when several threads ask at once.

    ``functools.cached_property`` builds twice under a race: the scheduler's jobs and web
    requests reach the same service together, and a second ``AssistantService`` registers its
    modules again. The build runs under the instance's service lock (re-entrant, since one
    service builds others).
    """

    def __init__(self, build: Callable[[Any], T]) -> None:
        self.build = build
        self.name = build.__name__

    def __set_name__(self, owner: type, name: str) -> None:
        self.name = name

    @overload
    def __get__(self, obj: None, owner: type | None = None) -> service[T]: ...
    @overload
    def __get__(self, obj: object, owner: type | None = None) -> T: ...
    def __get__(self, obj: object | None, owner: type | None = None) -> T | service[T]:
        if obj is None:
            return self
        found: dict[str, Any] = obj.__dict__
        if self.name in found:
            return found[self.name]
        with found["_service_lock"]:
            if self.name not in found:
                found[self.name] = self.build(obj)
            return found[self.name]


Clock = Callable[[], datetime]
LOGIN_KEY = "login:"
THEMES: dict[str, str | None] = {"light": "light", "dark": "dark", "device": None}
"""Theme choices (UIX-006): the stored value, ``None`` meaning match the device."""
RECOVERY_KEY = "recovery"
REMOVED_USER_NOTE = (
    "The data key is not rotated: a removed user who kept a copy of the data could still read it."
)


class Locked(Exception):
    """The vault is locked; log in first."""


class Unclaimed(Exception):
    """The instance has not been set up yet."""


class LoginFailed(Exception):
    pass


class LoginLocked(Exception):
    pass


LANGUAGES = ("en", "nl")
"""The instance languages (LNG-001)."""


class ActionRefused(Exception):
    """A user action that may not be done. The message is user-facing."""


@dataclass(frozen=True)
class Options:
    """Things tests and the runtime may change; production uses the defaults."""

    kdf: KdfParams = DEFAULT_KDF
    cloud_drivers: Mapping[str, CloudDriver] | None = None
    """Cloud storage drivers by name; ``None`` means Proton Drive and Google Drive (STO-006)."""
    llm_factory: ProviderFactory | None = None
    """Turns a chosen model into its provider; ``None`` means the real SDKs (LLM-010)."""
    name_finder: NameFinder | None = None
    """Finds names to hide; ``None`` means spaCy's pipelines in the image (RED-009)."""
    openrouter_url: str | None = None
    """OpenRouter's API; ``None`` means ``https://openrouter.ai/api/v1`` (CON-017)."""
    modules: tuple[Module, ...] = ()
    """Modules to declare at start besides the built-in ones; tests add synthetic ones."""
    builtin_modules: bool = True
    """Declare the built-in modules (``mail``); SCP-014.b turns them off to see none."""
    mail_source: MailSource | None = None
    """Reads mail servers; ``None`` means IMAP with the system's CAs (mail-source)."""
    text_extractor: TextExtractor | None = None
    fx_source: RateSource | None = None
    """Fetches exchange rates; ``None`` means the ECB data API (FX-002)."""
    ocr_engine: OcrEngine | None = None
    """Reads scans and photos; ``None`` means OCRmyPDF and Tesseract (ADR 0015)."""
    papers_dir: Path | None = None
    """Where the folder on this computer for the readable copy of the papers is; ``None`` means
    ``/papers``, mounted by the launcher (ARC-014, LCH-022)."""
    update_link: bool = False
    """The launcher's update link is registered on this computer (LCH-025, REL-025)."""
    bank_networks: Mapping[str, httpx2.BaseTransport] | None = None
    """Stand-ins for the banks' APIs by adapter name; ``None`` means the real hosts (SEB, SRB)."""
    release_feed: ReleaseFeed | None = None
    """Lists the newest releases; ``None`` means ``releases.json`` on autodo.now (REL-018)."""
    """Reads the text of filed files; ``None`` means PDFs with ``pypdf`` (documents/archive)."""


class Instance:
    def __init__(self, state: Path, clock: Clock, options: Options | None = None) -> None:
        self.paths = StatePaths(state)
        self.clock = clock
        self.options = options or Options()
        self.lockout = Lockout(self.paths.lockout_file, clock)
        self.update_note = UpdateNote(self.paths)
        self.sessions = Sessions(clock)
        self.notices = Notices()
        """Which views went stale, for the app's event stream (API-008, API-009)."""
        self._permanent = PermanentLease()
        self._lock = threading.RLock()
        self._service_lock = threading.RLock()
        self._settings: InstanceSettings | None = load_settings(self.paths)
        self._backend: StorageBackend | None = None
        self._vault: Vault | None = None
        self._keys: Keys | None = None
        self._store: SqliteStore | None = None
        self._unlock_listeners: list[Callable[[], None]] = [
            lambda: self.llm.register_keys(),
            lambda: self.mail.register_secrets(),
            lambda: self.calendar.register_secrets(),
            lambda: self.banks.register_secrets(),
        ]

    # ── state ───────────────────────────────────────────────────────────────
    @property
    def settings(self) -> InstanceSettings:
        if self._settings is None:
            raise Unclaimed
        return self._settings

    @property
    def instance_id(self) -> str:
        return self.settings.instance_id

    @property
    def lock(self) -> threading.RLock:
        """Held while the instance file or settings change."""
        return self._lock

    def reload_settings(self, settings: InstanceSettings) -> None:
        """Take the instance file the settings store just wrote (SET-011)."""
        with self._lock:
            old = self._settings
            self._settings = settings
        if old is not None and old.tailnet != settings.tailnet:
            self.calendar.tailscale_changed()  # Tailscale follows the switch (WEB-006)

    def claimed(self) -> bool:
        return self._settings is not None and self.vault.exists()

    def reload(self) -> None:
        """Forget cached state after the setup wizard or a restore wrote ``/state``."""
        with self._lock:
            self._settings = load_settings(self.paths)
            self._backend = None
            self._vault = None

    @property
    def backend(self) -> StorageBackend:
        if self._backend is None:
            storage = self.settings.storage
            if storage.driver != LOCAL_DIR:
                raise RuntimeError(f"unknown storage driver {storage.driver!r}")
            self._backend = LocalDir(storage.path)
        return self._backend

    @property
    def vault(self) -> Vault:
        if self._vault is None:
            self._vault = Vault(self.backend, self.options.kdf)
            self._vault.on_change(self._header_changed)
        return self._vault

    def on_unlock(self, listener: Callable[[], None]) -> None:
        self._unlock_listeners.append(listener)

    @property
    def unlocked(self) -> bool:
        return self._keys is not None

    @property
    def keys(self) -> Keys:
        if self._keys is None:
            raise Locked
        return self._keys

    @property
    def store(self) -> SqliteStore:
        if self._store is None:
            raise Locked
        return self._store

    @property
    def lease(self) -> Lease:
        """Without cloud storage the instance holds its own lease for good (STO-003.a); with it,
        the lease on the cloud folder decides (SHR-002)."""
        if self.unlocked and self.cloud.connected():
            return self.sharing
        return self._permanent

    def holds_lease(self) -> bool:
        return self.lease.holds_lease()

    def refuse_unless_holder(self) -> None:
        """Refuse a change to shared data on a reader (SHR-004.b)."""
        if not self.holds_lease():
            raise ActionRefused(self.sharing.refusal())

    def ready(self) -> bool:
        """The scheduler may look for due jobs: unlocked. Which jobs a reader runs is decided by
        :meth:`job_intervals` (CTR-006, SHR-004)."""
        return self.unlocked

    def replace_database(self, staged: Path) -> None:
        """Swap in an imported generation's database (SHR-004, SHR-007)."""
        with self._lock:
            keys = self.keys
            if self._store is not None:
                self._store.close()
                self._store = None
            for suffix in ("-wal", "-shm"):
                Path(f"{self.paths.db}{suffix}").unlink(missing_ok=True)
            self.paths.db.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            staged.replace(self.paths.db)
            self._store = SqliteStore.open(self.paths.db, keys.db, reconcile=dev_loop())
        self.notices.announce(TOPICS)  # API-009.d

    def attach(self, keys: Keys) -> None:
        """Open the database with ``keys``; the first unlock after a start (VLT-002.a)."""
        with self._lock:
            if self._keys is not None:
                return
            store = SqliteStore.open(self.paths.db, keys.db, reconcile=dev_loop())
            with store.session() as session:
                session.abandon_running_runs(INTERRUPTED, self.clock())
            self._store = store
            self._keys = keys
        for listener in self._unlock_listeners:
            try:
                listener()
            except Exception:
                log.exception("an unlock listener failed")

    def close(self) -> None:
        self.notices.end_all()
        with self._lock:
            if self._store is not None:
                self._store.close()
            self._store = None
            self._keys = None

    def attribution(self, actor: str) -> Attribution:
        return Attribution(actor, self.instance_id, self.clock())

    def record(
        self,
        actor: str,
        kind: str,
        code: str,
        facts: Facts | None = None,
        subject: str | None = None,
    ) -> None:
        """An audit entry: what happened as a code with its facts (USR-015)."""
        with self.store.session() as session:
            session.add_event(self.attribution(actor), kind, code, facts, subject)

    def instance_name(self) -> str:
        with self.store.session() as session:
            found = session.instance_name(self.instance_id)
        if found is None and self.cloud.connected():
            found = self.sharing.machine()
        return found or self.instance_id

    # ── login (USR-004, VLT-002) ────────────────────────────────────────────
    def login(self, name: str, password: str) -> str:
        """Unlock with ``name``'s password and start a session; return its token."""
        key = LOGIN_KEY + name
        if self.lockout.locked(key):
            raise LoginLocked
        try:
            keys = self.vault.unlock_user(name, password)
        except WrongSecret:
            self.lockout.fail(key)
            raise LoginFailed from None
        self.attach(keys)
        if self.cloud.connected():
            self.sharing.note_user(name)
        self.record(f"user:{name}", "login", "login", subject=name)
        return self.sessions.start(name)

    def login_passkey(
        self, origin: str, credential: dict[str, Any], prf: str
    ) -> tuple[str, str, Callable[[], None]]:
        """Log in with a passkey (USR-004.d): check it, unwrap its slot, start a session.
        Return the user, the session token, and the noting of the passkey's use (CFG-032) for the
        caller to run after answering: with cloud storage it waits for the lease, a network trip."""
        from autodo.passkeys import PasskeyFailedFor, PasskeyLoginFailed

        try:
            slot, count, output = self.passkeys.check_login(origin, credential, prf)
        except PasskeyFailedFor as exc:
            self.lockout.fail(LOGIN_KEY + exc.user)
            raise LoginFailed from None
        except PasskeyLoginFailed:
            raise LoginFailed from None
        key = LOGIN_KEY + slot.user
        if self.lockout.locked(key):
            raise LoginLocked
        try:
            keys = self.vault.unlock_passkey(slot, output)
        except WrongSecret:
            self.lockout.fail(key)
            raise LoginFailed from None
        self.attach(keys)
        used = self.clock().isoformat()

        def note_use() -> None:
            if self.holds_lease():
                self.vault.update_passkey(slot.id, count, used)

        if self.cloud.connected():
            self.sharing.note_user(slot.user)
        self.record(
            f"user:{slot.user}",
            "login",
            "login.passkey",
            {"label": slot.label},
            slot.user,
        )
        return slot.user, self.sessions.start(slot.user), note_use

    def logout(self, token: str, user: str) -> None:
        self.sessions.end(token)
        self.notices.end_session(token)
        self.record(f"user:{user}", "logout", "logout", subject=user)

    # ── users (USR-001 to USR-003) ──────────────────────────────────────────
    def users(self) -> list[UserRecord]:
        with self.store.session() as session:
            return session.list_users()

    def theme(self, name: str) -> str | None:
        """``name``'s theme: ``light``, ``dark`` or ``None`` to match the device (UIX-006)."""
        with self.store.session() as session:
            found = session.get_user(name)
        return None if found is None else found.theme

    def look(self, name: str) -> tuple[str | None, str | None]:
        """``name``'s stored text size and motion, or ``None`` for the default (UIX-030)."""
        with self.store.session() as session:
            return (
                session.get_user_setting(name, "look.text_size"),
                session.get_user_setting(name, "look.motion"),
            )

    def set_theme(self, name: str, theme: str) -> None:
        """Store ``name``'s own theme; ``device`` clears it. A preference, not an audit event."""
        if theme not in THEMES:
            raise ActionRefused("choose Light, Dark or Match my device")
        with self.store.session() as session:
            session.set_theme(name, THEMES[theme], self.attribution(f"user:{name}"))

    def chosen_area(self, name: str) -> int | None:
        """The area ``name`` has in view in the app, ``None`` for All areas (API-006)."""
        with self.store.session() as session:
            found = session.get_user(name)
        if found is None or found.area_id is None:
            return None
        areas = {a.id for a in self.scopes.areas()}
        return found.area_id if found.area_id in areas else None

    def choose_area(self, name: str, area_id: int | None) -> None:
        """Store the area in view; ``None`` is All areas. A preference, not an audit event."""
        if area_id is not None and area_id not in {a.id for a in self.scopes.areas()}:
            raise ActionRefused("there is no such area")
        with self.store.session() as session:
            session.set_user_area(name, area_id)

    # ── What's new ──────────────────────────────────────────────────────────
    def last_seen_version(self, name: str) -> str | None:
        with self.store.session() as session:
            found = session.get_user(name)
        return None if found is None else found.last_seen_version

    def mark_seen(self, name: str) -> None:
        """``name`` has seen What's new up to the running version. A preference, not an event."""
        with self.store.session() as session:
            session.set_last_seen_version(name, running_version())

    def add_user(self, by: str, name: str, password: str, password2: str) -> None:
        try:
            name = auth.check_user_name(name.strip())
            auth.check_new_password(password, password2)
        except auth.Rejected as exc:
            raise ActionRefused(str(exc)) from None
        with self._lock:
            if name in self.vault.header().users:
                raise ActionRefused(f"user {name!r} already exists")
            with self.store.session() as session:
                if session.get_user(name) is not None:
                    raise ActionRefused(f"user {name!r} already exists")
                session.add_user(name, self.attribution(f"user:{by}"), running_version())
                session.add_event(
                    self.attribution(f"user:{by}"), "user-added", "user.added", {"name": name}, name
                )
            self.vault.set_user_password(self.keys, name, password)

    def set_password(
        self, by: str, name: str, password: str, password2: str, keep: str | None = None
    ) -> None:
        try:
            auth.check_new_password(password, password2)
        except auth.Rejected as exc:
            raise ActionRefused(str(exc)) from None
        with self._lock:
            if name not in self.vault.header().users:
                raise ActionRefused(f"there is no user {name!r}")
            self.vault.set_user_password(self.keys, name, password)
        self.sessions.end_user(name, keep=keep)
        self.record(f"user:{by}", "password-set", "user.password", {"name": name}, name)

    def remove_user(self, by: str, name: str, keep: str | None = None) -> None:
        with self._lock:
            users = self.vault.header().users
            if name not in users:
                raise ActionRefused(f"there is no user {name!r}")
            if len(users) <= 1:
                raise ActionRefused("an instance needs at least one user, so the last one stays")
            self.vault.remove_user(name)
            with self.store.session() as session:
                session.remove_user(name)
                session.add_event(
                    self.attribution(f"user:{by}"),
                    "user-removed",
                    "user.removed",
                    {"name": name},
                    name,
                )
        self.sessions.end_user(name, keep=keep if name == by else None)

    # ── recovery (VLT-005) ──────────────────────────────────────────────────
    def recovery_locked(self) -> bool:
        return self.lockout.locked(RECOVERY_KEY)

    def unlock_with_recovery_key(self, recovery_key: str) -> Keys:
        if self.lockout.locked(RECOVERY_KEY):
            raise LoginLocked
        try:
            return self.vault.unlock_recovery(recovery_key)
        except WrongSecret:
            self.lockout.fail(RECOVERY_KEY)
            raise LoginFailed from None

    def recover(self, recovery_key: str, name: str, password: str, password2: str) -> None:
        """Set a new password for ``name`` with the recovery key (VLT-005.a)."""
        try:
            auth.check_new_password(password, password2)
        except auth.Rejected as exc:
            raise ActionRefused(str(exc)) from None
        keys = self.unlock_with_recovery_key(recovery_key)
        if name not in self.vault.header().users:
            raise ActionRefused(f"there is no user {name!r}")
        self.attach(keys)
        if not self.holds_lease():
            raise ActionRefused(
                self.sharing.refusal() + "; a new password can only be set on that computer"
            )
        self.vault.set_user_password(keys, name, password)
        self.sessions.end_user(name)
        self.record("recovery", "recovery", "user.recovered", {"name": name}, name)

    def replace_recovery_key(self, by: str, header: Header) -> None:
        self.vault.commit_recovery(self.keys, header)
        self.record(f"user:{by}", "recovery-key-replaced", "recovery_key.replaced")

    # ── instance settings (CFG-013, USR-008) ────────────────────────────────
    def rename(self, by: str, name: str) -> None:
        try:
            name = auth.check_instance_name(name)
        except auth.Rejected as exc:
            raise ActionRefused(str(exc)) from None
        with self.store.session() as session:
            old = session.instance_name(self.instance_id)
            if old == name:
                return
            by_at = self.attribution(f"user:{by}")
            session.rename_instance(self.instance_id, name, by_at)
            session.add_event(by_at, "setting", "computer.renamed", {"old": old, "name": name})

    def set_web(self, by: str, lan: bool, hostnames_text: str) -> bool:
        """Set LAN access and host names; return whether a restart is needed (CFG-013)."""
        try:
            names = tuple(
                dict.fromkeys(
                    auth.check_hostname(h) for h in hostnames_text.replace(",", "\n").split()
                )
            )
        except auth.Rejected as exc:
            raise ActionRefused(str(exc)) from None
        with self._lock:
            old = self.settings
            new = old.with_web(lan, names)
            if new == old:
                return False
            save_settings(self.paths, new)
            self._settings = new
        if old.lan != lan:
            self.record(f"user:{by}", "setting", "lan.on" if lan else "lan.off")
        if old.hostnames != names:
            code = "hostnames.set" if names else "hostnames.cleared"
            self.record(f"user:{by}", "setting", code, {"names": ", ".join(names)})
            return True
        return False

    def language(self) -> str:
        """The instance language, ``en`` or ``nl`` (LNG-001); English before setup."""
        return "en" if self._settings is None else self._settings.language

    def set_language(self, by: str, language: str) -> None:
        """Set the instance language; it applies from the next request (LNG-001)."""
        if language not in LANGUAGES:
            raise ActionRefused("choose Nederlands or English")
        with self._lock:
            old = self.settings
            if old.language == language:
                return
            new = replace(old, language=language)
            save_settings(self.paths, new)
            self._settings = new
        self.record(
            f"user:{by}", "setting", "language.set", {"old": old.language, "language": language}
        )

    # ── jobs (JOB-001) ──────────────────────────────────────────────────────
    @service
    def cloud(self) -> CloudService:
        from autodo.cloud import CloudService, default_drivers

        drivers = self.options.cloud_drivers
        return CloudService(self, default_drivers() if drivers is None else drivers)

    def set_cloud(
        self, cloud: CloudSettings | None, drives: tuple[CloudSettings, ...] | None = None
    ) -> None:
        """Store the backup target and, if given, the connected services in ``instance.json``
        (STO-004, STO-019). A backup target is always one of the services."""
        with self._lock:
            listed = self.settings.drives if drives is None else drives
            if cloud is not None and all(d.driver != cloud.driver for d in listed):
                listed = (*listed, cloud)
            new = replace(self.settings, cloud=cloud, drives=listed)
            save_settings(self.paths, new)
            self._settings = new

    @service
    def sharing(self) -> SharingService:
        from autodo.sharing import SharingService

        return SharingService(self)

    @service
    def llm(self) -> LlmService:
        from autodo.adapters.llm.factory import SdkFactory
        from autodo.llm import LlmService

        o = self.options
        if o.name_finder is not None:
            names = o.name_finder
        else:
            from autodo.adapters.names.spacy_finder import SpacyNameFinder

            names = SpacyNameFinder()
        return LlmService(self, o.llm_factory or SdkFactory(), names)

    @service
    def mail(self) -> MailService:
        from autodo.adapters.mail.imap import ImapSource
        from autodo.mail import MailService

        return MailService(self, self.options.mail_source or ImapSource())

    @service
    def todos(self) -> TodoService:
        from autodo.todos import TodoService

        return TodoService(self)

    @service
    def events(self) -> EventService:
        from autodo.events import EventService

        return EventService(self)

    @service
    def subscriptions(self) -> SubscriptionService:
        from autodo.subscriptions import SubscriptionService

        return SubscriptionService(self)

    @service
    def categories(self) -> CategoryService:
        from autodo.categories import CategoryService

        return CategoryService(self)

    @service
    def deadlines(self) -> DeadlineService:
        from autodo.deadlines import DeadlineService

        return DeadlineService(self)

    @service
    def calendar(self) -> CalendarService:
        from autodo.calendar_feed import CalendarService

        return CalendarService(self)

    @service
    def archive(self) -> ArchiveService:
        from autodo.adapters.ocr.ocrmypdf import OcrMyPdf
        from autodo.adapters.text.pdf import PdfText
        from autodo.archive import ArchiveService

        o = self.options
        return ArchiveService(self, o.text_extractor or PdfText(), o.ocr_engine or OcrMyPdf())

    @service
    def ledger(self) -> LedgerService:
        from autodo.adapters.statements.camt053 import Camt053Source
        from autodo.adapters.statements.mt940 import Mt940Source
        from autodo.ledger import LedgerService

        return LedgerService(self, (Camt053Source(), Mt940Source()))

    @service
    def banks(self) -> BankService:
        from autodo.banks import BankService

        return BankService(self)

    @service
    def inbox(self) -> InboxService:
        from autodo.inbox import InboxService

        return InboxService(self)

    @service
    def paper_copy(self) -> PaperCopyService:
        from autodo.adapters.storage.papers_dir import PapersDir
        from autodo.paper_copy import PaperCopyService

        folder = self.options.papers_dir
        return PaperCopyService(self, PapersDir(folder) if folder is not None else None)

    @service
    def net_worth(self) -> NetWorthService:
        from autodo.net_worth import NetWorthService

        return NetWorthService(self)

    @service
    def fx_rates(self) -> FxRateService:
        from autodo.adapters.fx.ecb import EcbRates
        from autodo.fx_rates import FxRateService

        return FxRateService(self, self.options.fx_source or EcbRates())

    @service
    def release_check(self) -> ReleaseCheckService:
        from autodo.adapters.net.release_feed import AutodoNowFeed
        from autodo.release_check import ReleaseCheckService

        return ReleaseCheckService(self, self.options.release_feed or AutodoNowFeed())

    @service
    def reconciliation(self) -> ReconciliationService:
        from autodo.reconciliation import ReconciliationService

        return ReconciliationService(self)

    @service
    def vat(self) -> VatService:
        from autodo.vat import VatService

        return VatService(self)

    @service
    def scopes(self) -> ScopeService:
        from autodo.scopes import ScopeService

        return ScopeService(self)

    @service
    def tuning(self) -> TuningService:
        from autodo.tuning import TuningService

        return TuningService(self)

    @service
    def subjects(self) -> SubjectService:
        from autodo.subjects import SubjectService

        return SubjectService(self)

    @service
    def id_papers(self) -> IdPaperService:
        from autodo.id_papers import IdPaperService

        return IdPaperService(self)

    @service
    def warranties(self) -> WarrantyService:
        from autodo.warranties import WarrantyService

        return WarrantyService(self)

    @service
    def search(self) -> SearchService:
        from autodo.search import SearchService

        return SearchService(self)

    @service
    def find(self) -> FindService:
        from autodo.find import FindService

        return FindService(self)

    @service
    def assistant(self) -> AssistantService:
        from autodo.assistant import AssistantService

        return AssistantService(self)

    @service
    def chat(self) -> ChatService:
        from autodo.chat import ChatService

        return ChatService(self)

    @service
    def passkeys(self) -> PasskeyService:
        from autodo.passkeys import PasskeyService

        return PasskeyService(self)

    @service
    def phones(self) -> PhoneService:
        from autodo.phones import PhoneService

        return PhoneService(self)

    @service
    def profile(self) -> ProfileService:
        from autodo.profile import ProfileService

        return ProfileService(self)

    @service
    def setting_store(self) -> SettingStore:
        from autodo.settings import SettingStore

        return SettingStore(self)

    @service
    def briefing(self) -> BriefingService:
        from autodo.briefing import BriefingService

        return BriefingService(self)

    @service
    def today(self) -> TodayService:
        from autodo.today import TodayService

        return TodayService(self)

    def histories(self) -> dict[str, JobHistory]:
        with self.store.session() as session:
            return session.job_histories()

    def latest_starts(self) -> dict[str, datetime | None]:
        return {job: h.latest_start for job, h in self.histories().items()}

    def job_intervals(self) -> dict[str, timedelta]:
        """Each job's interval; ``mail-sweep`` only while this instance has a mailbox (MIN-002)."""
        if self.unlocked and self.cloud.connected() and not self.holds_lease():
            # a reader runs only the import (SHR-004, STO-008.d)
            return {SYNC_JOB: self.cloud.interval()}
        intervals = dict(INTERVALS)
        if self.unlocked and self.cloud.connected():
            intervals[SYNC_JOB] = self.cloud.interval()
        if self.unlocked and self.mail.sweeps():
            intervals[SWEEP_JOB] = timedelta(minutes=self.mail.interval())
        if self.unlocked and self.inbox.sweeps():
            intervals[INBOX_JOB] = INBOX_INTERVAL
        if self.unlocked and self.paper_copy.place() == "this_computer":
            intervals[PAPER_COPY_JOB] = PAPER_COPY_INTERVAL
        elif self.unlocked and self.paper_copy.on_service() is not None:
            intervals[PAPER_COPY_JOB] = PAPER_COPY_SERVICE_INTERVAL  # ARC-014.d
        if self.unlocked and self.fx_rates.enabled():
            intervals[FX_JOB] = FX_INTERVAL
        if self.unlocked and self.banks.fetching():
            intervals[BANK_JOB] = BANK_INTERVAL
        if self.unlocked and self.search.embeds():
            intervals[SEARCH_EMBED_JOB] = SEARCH_EMBED_INTERVAL
        if self.unlocked and self.release_check.enabled():
            # once at every start, then daily (REL-019)
            started = self.release_check.checked_since_start
            intervals[RELEASE_JOB] = RELEASE_INTERVAL if started else timedelta(0)
        return intervals

    def run_job(
        self,
        job: str,
        interrupted: Callable[[], bool] = lambda: False,
        started_by: str | None = None,
    ) -> JobOutcome:
        """Run one job under its lock and record it (JOB-001, JOB-002, CTR-006.c). A reader runs
        only ``sync``, which imports there (SHR-004)."""
        if job != "sync":
            self.refuse_unless_holder()
        if job == "memory-update":
            work = self.scopes.run_memory_update
        elif job == SWEEP_JOB:
            work = self.mail.sweep
        elif job == DEADLINES_JOB:

            def work() -> str:
                if self.options.builtin_modules:
                    found = (
                        self.subscriptions.check(),
                        self.categories.check(),
                        self.banks.check(),
                        self.deadlines.check(),
                    )
                    return "; ".join(found)
                return self.deadlines.check()

        elif job == FX_JOB:
            work = self.fx_rates.fetch
        elif job == BANK_JOB:
            work = self.banks.fetch_all
        elif job == SEARCH_REINDEX_JOB:
            work = self.search.reindex
        elif job == SEARCH_EMBED_JOB:

            def work() -> str:
                return self.search.embed(interrupted)

        elif job == RELEASE_JOB:
            work = self.release_check.check
        elif job == INBOX_JOB:

            def work() -> str:
                return self.inbox.sweep(interrupted)

        elif job == PAPER_COPY_JOB:
            work = self.paper_copy.update
        elif job == "sync":
            work = self.cloud.work(job, interrupted)

        else:
            work = self.cloud.work(job, interrupted)

        def guarded() -> str:
            try:
                return work()
            except Exception:
                if interrupted():
                    raise JobFailed(INTERRUPTED) from None
                raise

        runner = JobRunner(
            self.store,
            self.instance_id,
            lambda name: job_lock(self.paths.locks, name),
            self.clock,
        )
        try:
            return runner.run(job, guarded, started_by)
        finally:
            self.notices.announce(job_topics(job))  # API-009.b

    def _header_changed(self, header: Header) -> None:
        if self._keys is None:
            return
        try:
            self.cloud.header_changed(header.to_bytes())
        except Exception:
            log.exception("the vault header in cloud storage could not be updated")
