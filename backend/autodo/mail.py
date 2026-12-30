"""Mail on an instance: connections, the sweep, triage, mailbox actions, pages and health.

The composition root for ``core/mail`` (mail-source design 1): it binds the sweep's rules to the
instance's store, object store, clock and mail source, validates what users submit, and records
it in the audit log. Nothing here is specific to one mail provider.

After the imports, the same run places and triages new mail (mail-triage design 4) and requests
the mailbox tools for each category through the assistant's executor, so autonomy, the action
log and undo apply to every change in a mailbox (MTR-006, MBX).
"""

from __future__ import annotations

import dataclasses
import hashlib
import logging
from collections.abc import Callable, Generator, Mapping
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import TYPE_CHECKING, Any, cast

from autodo.adapters.calendar import ics_read
from autodo.core import redaction as secrets
from autodo.core.assistant.tools import Call, Effect, Kind, Level, Place, Sureness, Tool
from autodo.core.events.extract import Found, found_events, names_date
from autodo.core.events.files import combined
from autodo.core.events.rules import CHANGE as EVENT_CHANGE
from autodo.core.events.rules import CREATE as EVENT_CREATE
from autodo.core.jobs import JobFailed
from autodo.core.llm.gateway import Answered, GatewayError
from autodo.core.llm.gateway import Outcome as Reply
from autodo.core.llm.workloads import PER_MILLE, Workload
from autodo.core.mail import offers as of
from autodo.core.mail import parse, reading
from autodo.core.mail import shelf as sh
from autodo.core.mail import triage as tr
from autodo.core.mail import waiting as wt
from autodo.core.mail.rules import (
    BEHIND_HOURS,
    INBOX,
    SPECIAL_USE,
    SWEEP_DEFAULT,
    SWEEP_SETTING,
    ConnectionFields,
    Rejected,
    TidyFields,
    check_connection,
    check_days,
    check_interval,
    check_tidy,
    completed_mailbox,
    sent_mailbox,
    stable_id,
    swept,
)
from autodo.core.memory.update import AREA_QUESTION
from autodo.core.objects import ObjectIntegrityError, ObjectStore
from autodo.core.scopes.modules import Module
from autodo.core.todos.rules import CREATE as TODO_CREATE
from autodo.core.todos.rules import DONE as TODO_DONE
from autodo.core.todos.rules import (
    TodoRejected,
    check_title,
    clean_details,
    parse_due,
    stands,
)
from autodo.core.tuning import joined
from autodo.events import Source
from autodo.ports.archive import Document
from autodo.ports.assistant import ASSISTANT, Action, State
from autodo.ports.mail import (
    CertificateInfo,
    CertificateNotTrusted,
    Location,
    Mailbox,
    MailboxRecord,
    MailConnection,
    MailConnectionRecord,
    MailError,
    MailRecord,
    MailSource,
    MailWriter,
    MessageMeta,
    MessageNotFound,
    NewMail,
    Triage,
    Unreachable,
    Wait,
    WaitingAction,
    WriteAllowed,
)
from autodo.ports.scopes import Outcome, ScopeMissing
from autodo.ports.store import Facts
from autodo.ports.todos import Todo, TodoState
from autodo.scopes import LOW_CONFIDENCE, UNKNOWN_SCOPE
from autodo.scopes import ActionRefused as UndoRefused
from autodo.tuning import Entry, Sorted

if TYPE_CHECKING:
    from autodo.adapters.sqlite.store import SqliteSession
    from autodo.instance import Instance

log = logging.getLogger(__name__)
SWEEP_JOB = "mail-sweep"
ACTOR = f"job:{SWEEP_JOB}"
NOT_FOUND = str(MessageNotFound())
NOT_HERE = "not reachable here"
PAGE = 50
DESCRIPTION = (
    "Mail from your mailboxes: imported, kept and shown here, sorted into noise, fyi, action "
    "and document, and, where you turn it on, tidied in the mailbox."
)
WORKLOADS: tuple[Workload, ...] = (tr.MAIL_TRIAGE, tr.MAIL_EXTRACT_ACTIONS, wt.MAIL_AWAITS_REPLY)
ADAPTER_VERSION = "imap-1"
PENDING, WAITING, DONE = "pending", "waiting", "done"
SEEN = "\\Seen"
EVENT_TOOLS = (EVENT_CREATE, EVENT_CHANGE)
DUE, LATER, FINISHED, FAILED = "due", "waiting", "done", "failed"
"""The states of a mail's follow-up steps (MTR-010, MTR-011)."""
PDF = "application/pdf"
_STATEMENT_TYPES = ("text/plain", "application/octet-stream")
_STATEMENT_SUFFIXES = (".xml", ".053", ".sta", ".940", ".mt940", ".txt")
"""Attachments offered to the ledger as possible bank statements (MTR-014, ledger-mt940 D4)."""
"""Who disagreed when a mail is moved back in another mail app (MTR-013)."""
_MAIL = {"mail": {"type": "integer"}}


class ActionRefused(Exception):
    """A user action that may not be done. The message is user-facing."""


@dataclass(frozen=True, slots=True)
class TestResult:
    ok: bool
    state: str
    message: str
    certificate: CertificateInfo | None = None


@dataclass(frozen=True, slots=True)
class Estimate:
    days: int
    since: datetime
    count: int
    size: int
    mailboxes: list[tuple[str, int]]


@dataclass(frozen=True, slots=True)
class MailView:
    mail: MailRecord
    connection: str
    connection_removed: bool
    scope: str
    locations: list[Location]
    batch: tuple[str, datetime] | None
    body: str
    attachments: list[parse.Attachment]
    triage: Triage | None = None
    actions: tuple[Action, ...] = ()
    waiting: tuple[WaitingAction, ...] = ()
    todos: tuple[Todo, ...] = ()
    """The todos that follow it up (MTR-010)."""
    documents: tuple[Document, ...] = ()
    """The documents filed from it (MTR-011)."""
    scope_id: int | None = None
    reading: tuple[reading.Block, ...] = ()
    """The mail for reading (MIN-014)."""
    webmail: str = ""
    """Its connection's web mail (CON-022)."""
    account: str = ""
    """Its connection's user name."""

    @property
    def pending(self) -> list[Action]:
        return [a for a in self.actions if a.state is State.PROPOSED]


@dataclass(frozen=True, slots=True)
class AreaAnswer:
    """Where a mail was before its area was answered, to undo the answer (MTR-035)."""

    scope_id: int
    placed_by: str
    mark: str


class ShelfRefused(ActionRefused):
    """Putting a mail away was refused; ``code`` says why (MTR-023)."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True)
class Shelved:
    """A mail on the Mail screen: its folder, its line and its card (MTR-020, MTR-021)."""

    mail: MailRecord
    folder: sh.Folder | None
    """``None`` for noise, which is only counted."""
    line: str
    """The gist, or the subject when triage gave none."""
    card: str | None
    """The title of its card on Today."""
    at: datetime
    card_id: str | None = None
    """The id of its todo's card, which ``Go to todo`` opens (MTR-024)."""
    sent: bool = False
    """Imported only from the sent mailbox: its row names its recipient (MTR-039)."""
    later: date | None = None
    """When no card of it is on Today yet: the day the first comes (MTR-045)."""


@dataclass(frozen=True, slots=True)
class HealthRow:
    connection: MailConnectionRecord
    here: bool
    state: str
    behind: bool
    count: int


@dataclass
class _Run:
    """One connection's sweep: its batch, counts and notes."""

    connection: MailConnectionRecord
    batch_id: int | None = None
    new: int = 0
    notes: list[str] = dataclasses.field(default_factory=list[str])
    caps: frozenset[str] = frozenset()
    boxes: list[Mailbox] = dataclasses.field(default_factory=list[Mailbox])
    triaged: int = 0
    left: int = 0
    applied: int = 0
    proposed: int = 0
    failed: int = 0
    errors: list[str] = dataclasses.field(default_factory=list[str])
    """The errors of the failed actions, in order; the run names the first (MBX-008)."""

    @property
    def names(self) -> set[str]:
        return {b.name for b in self.boxes if not b.has("\\Noselect")}

    def counts(self) -> list[str]:
        """The run message's counts for this connection; zero counts are left out (MTR-009)."""

        def plural(n: int, word: str) -> str:
            return f"{n} {word}{'' if n == 1 else 's'}"

        parts = [f"{self.new} new"]
        if self.triaged:
            parts.append(f"{self.triaged} triaged")
        if self.left:
            parts.append(f"{self.left} waiting for triage")
        if self.applied:
            parts.append(plural(self.applied, "action") + " applied")
        if self.proposed:
            parts.append(f"{self.proposed} proposed")
        return parts + self.notes


@dataclass(frozen=True, slots=True)
class MadeTodo:
    """A todo made from a mail on request, and what undoes it (MTR-033)."""

    action_id: int
    was: str | None
    """The mail's category before."""
    events: tuple[int, ...] = ()
    """The actions that put its events on the Calendar."""


@dataclass(frozen=True, slots=True)
class AlwaysAway:
    """A mail put away for good as noise, and what undoes it (MTR-044, MTR-047)."""

    was: str | None
    """The mail's category before; ``None`` when it needed review."""
    before: tuple[int, ...]
    """The mail's actions before the press: the ones after it are the press's own."""
    had_example: bool
    """Whether the mail was an example of ``mail.triage`` before."""
    review: str | None = None
    """Why it needed review before (MTR-047)."""
    reason: str | None = None
    """The model's reason then."""


class MailService:
    def __init__(self, instance: Instance, source: MailSource) -> None:
        self.instance = instance
        self.source = source
        self._writers: dict[int, MailWriter] | None = None
        self._stack: ExitStack | None = None

    # ── plumbing ────────────────────────────────────────────────────────────
    @contextmanager
    def _session(self) -> Generator[SqliteSession]:
        with self.instance.store.session() as session:
            yield session

    def _now(self) -> datetime:
        return self.instance.clock()

    def _audit(
        self, by: str, kind: str, code: str, facts: Facts, subject: str | None = None
    ) -> None:
        self.instance.record(f"user:{by}", kind, code, facts, subject)

    def register_secrets(self) -> None:
        """Keep every stored mail password out of logs, pages and job messages (CON-003)."""
        with self._session() as session:
            for c in session.list_mail_connections(include_removed=True):
                secrets.register(c.password)

    # ── connections (CON-008 to CON-011) ────────────────────────────────────
    def connections(self) -> list[MailConnectionRecord]:
        with self._session() as session:
            return session.list_mail_connections()

    def all_connections(self) -> list[MailConnectionRecord]:
        with self._session() as session:
            return session.list_mail_connections(include_removed=True)

    def here(self, connection: MailConnectionRecord) -> bool:
        return connection.tied_instance_id == self.instance.instance_id

    def connection(self, connection_id: int) -> MailConnectionRecord:
        with self._session() as session:
            found = session.get_mail_connection(connection_id)
        if found is None or found.removed_at is not None:
            raise ActionRefused("there is no such mailbox")
        return found

    def _editable(self, connection_id: int) -> MailConnectionRecord:
        found = self.connection(connection_id)
        if not self.here(found):
            raise ActionRefused(f"{found.name} is tied to another computer and is {NOT_HERE}")
        return found

    def _check(
        self,
        name: str,
        host: str,
        port: str,
        security: str,
        user: str,
        scope_id: str,
        sweep_sent: bool,
        except_id: int | None = None,
        webmail: str = "",
    ) -> ConnectionFields:
        try:
            fields = check_connection(
                name, host, port, security, user, scope_id, sweep_sent, webmail
            )
        except Rejected as exc:
            raise ActionRefused(str(exc)) from None
        scopes = {s.id for s in self.instance.scopes.scopes()}
        if fields.scope_id not in scopes:
            raise ActionRefused("choose the area new mail goes to")
        for other in self.connections():
            if other.name == fields.name and other.id != except_id:
                raise ActionRefused(f"a mailbox named {fields.name} already exists")
        return fields

    def add_connection(
        self,
        by: str,
        name: str,
        host: str,
        port: str,
        security: str,
        user: str,
        password: str,
        scope_id: str,
        sweep_sent: bool,
        tidy: TidyFields | None = None,
        webmail: str = "",
    ) -> MailConnectionRecord:
        """Add a connection; a preset may fill in its mailbox action settings (CON-011.d)
        and its web mail (CON-022)."""
        fields = self._check(
            name, host, port, security, user, scope_id, sweep_sent, webmail=webmail
        )
        if not password:
            raise ActionRefused("enter the password for this mailbox")
        if tidy is not None:
            try:
                tidy = check_tidy(
                    tidy.label_mode,
                    tidy.label_prefix,
                    tidy.completed_folder,
                )
            except Rejected as exc:
                raise ActionRefused(str(exc)) from None
        secrets.register(password)
        at = self.instance.attribution(f"user:{by}")
        with self._session() as session:
            new_id = session.add_mail_connection(
                fields, password, self.instance.instance_id, at, tidy
            )
            session.add_event(
                at,
                "mail-connection-added",
                "mailbox.added",
                {
                    "name": fields.name,
                    "user": fields.user,
                    "server": f"{fields.host}:{fields.port}",
                    "security": fields.security.value,
                },
                fields.name,
            )
        return self.connection(new_id)

    def update_connection(
        self,
        by: str,
        connection_id: int,
        name: str,
        host: str,
        port: str,
        security: str,
        user: str,
        password: str,
        scope_id: str,
        sweep_sent: bool,
    ) -> None:
        """Change a connection; its web mail stays the one its preset gave it (CON-022)."""
        old = self._editable(connection_id)
        fields = self._check(
            name,
            host,
            port,
            security,
            user,
            scope_id,
            sweep_sent,
            connection_id,
            old.webmail,
        )
        if password:
            secrets.register(password)
        moved = (fields.host, fields.port) != (old.host, old.port)
        changes: dict[str, str | None] = {
            label: f"{before} → {after}"
            for label, before, after in (
                ("new_name", old.name, fields.name),
                ("server", f"{old.host}:{old.port}", f"{fields.host}:{fields.port}"),
                ("security", old.security.value, fields.security.value),
                ("user", old.user, fields.user),
                ("sent", old.sweep_sent, fields.sweep_sent),
                ("area", old.scope_id, fields.scope_id),
            )
            if before != after
        }
        changes["password"] = "new" if password else None
        changes["certificate"] = "forgotten" if moved and old.pinned else None
        at = self.instance.attribution(f"user:{by}")
        with self._session() as session:
            session.update_mail_connection(connection_id, fields, password or None, moved, at)
            session.add_event(
                at,
                "mail-connection-changed",
                "mailbox.changed",
                {"name": old.name, **changes},
                fields.name,
            )

    def remove_connection(self, by: str, connection_id: int) -> None:
        old = self.connection(connection_id)
        with self._session() as session:
            session.remove_mail_connection(connection_id, self._now())
            session.add_event(
                self.instance.attribution(f"user:{by}"),
                "mail-connection-removed",
                "mailbox.removed",
                {"name": old.name},
                old.name,
            )

    # ── testing and trusting the certificate (CON-009, CON-010) ─────────────
    def test_connection(self, by: str, connection_id: int) -> TestResult:
        c = self._editable(connection_id)
        started = self._now()
        try:
            with self.source.connect(c.settings()) as conn:
                boxes = conn.mailboxes()
                inbox = conn.status(INBOX)
                sent = sent_mailbox(boxes)
                caps = conn.capabilities()
                moves = "MOVE" in caps
            took = max(0.0, (self._now() - started).total_seconds())
            completed = completed_mailbox(boxes, c.completed_folder)
            parts = [
                f"reachable in {took:.1f} s",
                f"{inbox.messages} message{'s' if inbox.messages != 1 else ''} in INBOX",
                f"sent mailbox {sent}" if sent else "no sent mailbox found",
                "moves supported" if moves else "moves not supported",
                f"completed folder: {completed}"
                if completed
                else f"completed folder {c.completed_folder} not found",
                self._label_support(c, caps),
            ]
            result = TestResult(True, "reachable", ", ".join(parts))
        except MailError as exc:
            result = self._failure(c, exc)
        message = secrets.redact(result.message)
        with self._session() as session:
            session.record_mail_test(c.id, self._now(), result.ok, message, result.state)
        return dataclasses.replace(result, message=message)

    def _failure(self, c: MailConnectionRecord, exc: MailError) -> TestResult:
        if isinstance(exc, CertificateNotTrusted):
            cert = exc.certificate
            with self._session() as session:
                session.set_mail_pending_certificate(c.id, cert)
            if exc.first_time:
                return TestResult(
                    False,
                    "certificate not trusted",
                    f"certificate not trusted yet: fingerprint {cert.fingerprint}",
                    cert,
                )
            return TestResult(
                False,
                "certificate changed",
                f"certificate changed: new fingerprint {cert.fingerprint}",
                cert,
            )
        if exc.state == "login failed":
            return TestResult(False, "login failed", "login failed")
        reason = str(exc) or "could not connect"
        if "STARTTLS" in reason:
            return TestResult(False, "not reachable", "server does not offer STARTTLS")
        return TestResult(False, "not reachable", f"not reachable: {reason}")

    def trust_certificate(self, by: str, connection_id: int, fingerprint: str) -> None:
        c = self._editable(connection_id)
        pending = c.pending_cert
        if pending is None or pending.fingerprint != fingerprint:
            raise ActionRefused(
                "that certificate is no longer the one the server shows; test again"
            )
        with self._session() as session:
            session.set_mail_certificate(c.id, fingerprint, None)
            session.add_event(
                self.instance.attribution(f"user:{by}"),
                "mail-certificate-trusted",
                "mailbox.certificate",
                {"name": c.name, "fingerprint": fingerprint, "certificate": pending.subject},
                c.name,
            )

    # ── settings (MIN-002.b) ────────────────────────────────────────────────
    def interval(self) -> int:
        with self._session() as session:
            raw = session.get_setting(SWEEP_SETTING)
        return int(raw) if raw else SWEEP_DEFAULT

    def set_interval(self, by: str, text: str) -> int:
        try:
            minutes = check_interval(text)
        except Rejected as exc:
            raise ActionRefused(str(exc)) from None
        old = self.interval()
        if minutes == old:
            return minutes
        at = self.instance.attribution(f"user:{by}")
        with self._session() as session:
            session.set_setting(SWEEP_SETTING, str(minutes), at)
            session.add_event(at, "setting", "mail.interval", {"old": old, "minutes": minutes})
        return minutes

    def sweeps(self) -> bool:
        """Whether this instance has a mailbox to sweep (the job is due only then)."""
        return any(self.here(c) for c in self.connections())

    # ── backfill (MIN-006) ──────────────────────────────────────────────────
    def _since(self, days: int) -> datetime:
        today = self._now().astimezone(UTC).date()
        return datetime(today.year, today.month, today.day, tzinfo=UTC) - timedelta(days=days)

    def older(self, connection_id: int) -> tuple[datetime, int | None]:
        """Where its mail starts, and the days of a confirmed backfill not brought in yet."""
        c = self.connection(connection_id)
        with self._session() as session:
            boxes = session.mailboxes_of(c.id)
        since = min((b.from_at for b in boxes), default=c.created_at)
        busy = [b.backfill_days for b in boxes if b.backfill_days and not b.backfill_done]
        return since, max(busy) if busy else None

    def estimate(self, connection_id: int, days_text: str) -> Estimate:
        c = self._editable(connection_id)
        try:
            days = check_days(days_text)
        except Rejected as exc:
            raise ActionRefused(str(exc)) from None
        since = self._since(days)
        per: list[tuple[str, int]] = []
        count = size = 0
        try:
            with self.source.connect(c.settings()) as conn:
                for name in swept(conn.mailboxes(), c.sweep_sent):
                    status = conn.examine(name)
                    with self._session() as session:
                        state = session.mailbox_state(c.id, name)
                    limit = state.start_uid if state else status.uidnext
                    uids = [u for u in conn.uids_since(since) if u < limit]
                    metas = conn.metas(uids)
                    per.append((name, len(metas)))
                    count += len(metas)
                    size += sum(m.size for m in metas)
        except MailError as exc:
            raise ActionRefused(f"{c.name}: {self._failure(c, exc).message}") from None
        return Estimate(days, since, count, size, per)

    def confirm_backfill(
        self, by: str, connection_id: int, days_text: str, tidy: bool = False
    ) -> Estimate:
        c = self._editable(connection_id)
        estimate = self.estimate(connection_id, days_text)
        now = self._now()
        with self.source.connect(c.settings()) as conn:
            for name in swept(conn.mailboxes(), c.sweep_sent):
                status = conn.examine(name)
                with self._session() as session:
                    state = session.mailbox_state(c.id, name) or self._first_state(
                        c, name, status.uidvalidity, status.uidnext, now
                    )
                    session.save_mailbox(
                        dataclasses.replace(
                            state,
                            from_at=min(state.from_at, estimate.since),
                            backfill_days=estimate.days,
                            backfill_since=estimate.since,
                            backfill_by=by,
                            backfill_at=now,
                            backfill_done=False,
                            backfill_tidy=tidy,
                        )
                    )
        self._audit(
            by,
            "mail-backfill",
            "mail.backfill_tidy" if tidy else "mail.backfill",
            {
                "name": c.name,
                "days": estimate.days,
                "mails": estimate.count,
                "size": estimate.size,
                "mailboxes": ", ".join(f"{n}: {k}" for n, k in estimate.mailboxes),
            },
            c.name,
        )
        return estimate

    @staticmethod
    def _first_state(
        c: MailConnectionRecord, name: str, uidvalidity: int, uidnext: int, now: datetime
    ) -> MailboxRecord:
        """A mailbox seen for the first time starts at its next UID (MIN-005)."""
        return MailboxRecord(c.id, name, uidvalidity, max(uidnext - 1, 0), uidnext, now)

    # ── the sweep (MIN-002 to MIN-005, MIN-009, MIN-011, MIN-012) ───────────
    def sweep(self) -> str:
        """The ``mail-sweep`` job: every mailbox of this instance; a failure fails the run."""
        lines: list[str] = []
        failed = False
        connections = [c for c in self.connections() if self.here(c)]
        if not connections:
            return "no mailbox on this computer"
        for c in connections:
            run = _Run(c)
            try:
                self._sweep(run)
                self._triage_run(run)
            except MailError as exc:
                failed = True
                result = self._failure(c, exc)
                note = f" ({run.new} new before that)" if run.new else ""
                lines.append(f"{c.name}: {result.message}{note}")
                with self._session() as session:
                    session.record_mail_sweep(c.id, self._now(), result.state, result.message)
                continue
            except ScopeMissing:
                failed = True
                lines.append(f"{c.name}: its default scope no longer exists; choose another one")
                with self._session() as session:
                    session.record_mail_sweep(c.id, self._now(), "failed", "no default scope")
                continue
            with self._session() as session:
                session.record_mail_sweep(c.id, self._now(), "reachable", None)
            if run.failed:
                failed = True
                word = "action" if run.failed == 1 else "actions"
                first = f": {run.errors[0]}" if run.errors else ""
                lines.append(
                    f"{c.name}: {run.failed} {word} failed ({', '.join(run.counts())}){first}"
                )
            else:
                lines.append(f"{c.name}: " + ", ".join(run.counts()))
        message = secrets.redact("; ".join(lines))
        if failed:
            raise JobFailed(message)
        return message

    def _sweep(self, run: _Run) -> None:
        c = run.connection
        with self.source.connect(c.settings()) as conn:
            run.boxes = conn.mailboxes()
            run.caps = conn.capabilities()
            for name in swept(run.boxes, c.sweep_sent):
                self._sweep_mailbox(run, conn, name)

    def _sweep_mailbox(self, run: _Run, conn: MailConnection, name: str) -> None:
        c = run.connection
        status = conn.examine(name)
        now = self._now()
        with self._session() as session:
            state = session.mailbox_state(c.id, name)
            if state is None:
                state = self._first_state(c, name, status.uidvalidity, status.uidnext, now)
                session.save_mailbox(state)
                return
        if state.uidvalidity != status.uidvalidity:
            run.notes.append(f"{name} was renumbered")
            self._rescan(run, conn, name, state, status.uidvalidity)
            state = dataclasses.replace(
                state, uidvalidity=status.uidvalidity, last_uid=max(status.uidnext - 1, 0)
            )
            with self._session() as session:
                # Mail missing from a renumbered inbox may still turn up; the next check says.
                keep_lost = name.upper() == INBOX
                session.drop_locations(c.id, name, status.uidvalidity, keep_lost=keep_lost)
                session.save_mailbox(state)
        else:
            new = conn.uids_from(state.last_uid + 1)
            self._import(run, conn, name, state.uidvalidity, new, backfill=False, advance=True)
            if name.upper() == INBOX:
                self._left_elsewhere(conn, c.id, name, state.uidvalidity)
        if state.backfill_since is not None and not state.backfill_done:
            with self._session() as session:
                state = session.mailbox_state(c.id, name) or state
            since = state.backfill_since
            if since is None:
                return
            old = [u for u in conn.uids_since(since) if u <= state.last_uid]
            self._import(
                run,
                conn,
                name,
                state.uidvalidity,
                old,
                backfill=True,
                advance=False,
                tidy=state.backfill_tidy,
            )
            with self._session() as session:
                session.save_mailbox(dataclasses.replace(state, backfill_done=True))

    def _rescan(
        self, run: _Run, conn: MailConnection, name: str, state: MailboxRecord, uidvalidity: int
    ) -> None:
        """A renumbered mailbox: known mail gets its new location, nothing is duplicated."""
        uids = conn.uids_from(1)
        wanted = [
            m.uid
            for m in conn.metas(uids)
            if m.internal_date is None or m.internal_date >= state.from_at or self._known(run, m)
        ]
        self._import(run, conn, name, uidvalidity, wanted, backfill=False, advance=False)

    def _known(self, run: _Run, meta: MessageMeta) -> bool:
        sid = stable_id(meta.email_id, meta.message_id, None)
        if sid is None:
            return False
        with self._session() as session:
            return session.mail_by_stable_id(run.connection.id, sid) is not None

    def _objects(self) -> ObjectStore:
        return ObjectStore(self.instance.backend, self.instance.keys)

    def _batch(self, run: _Run) -> int:
        if run.batch_id is None:
            with self._session() as session:
                run.batch_id = session.add_batch(
                    f"mail:{run.connection.id}",
                    ADAPTER_VERSION,
                    self.instance.attribution(ACTOR),
                )
        return run.batch_id

    def _import(
        self,
        run: _Run,
        conn: MailConnection,
        mailbox: str,
        uidvalidity: int,
        uids: list[int],
        *,
        backfill: bool,
        advance: bool,
        tidy: bool = False,
    ) -> None:
        """Import each message once, one transaction per message (MIN-003, MIN-004, MIN-009.c).

        A new mail is queued for triage: categorised only from ``INBOX``, tidied only from
        ``INBOX`` and, for backfill, only when asked (MTR-005).
        """
        c = run.connection
        if not uids:
            return
        for meta in sorted(conn.metas(uids), key=lambda m: m.uid):
            sid = stable_id(meta.email_id, meta.message_id, None)
            if sid is not None:
                with self._session() as session:
                    found = session.mail_by_stable_id(c.id, sid)
                    if found is not None:
                        if mailbox.upper() == INBOX:
                            self._moved_back(session, found)
                            self._back_in_inbox(session, found)
                        session.add_location(c.id, mailbox, uidvalidity, meta.uid, found)
                        if advance:
                            session.set_last_uid(c.id, mailbox, meta.uid)
                        continue
            fetched = conn.fetch(meta.uid)
            if fetched is None:
                if advance:
                    with self._session() as session:
                        session.set_last_uid(c.id, mailbox, meta.uid)
                continue
            sha = self._objects().put(fetched.raw)
            sid = sid or stable_id(None, None, sha)
            assert sid is not None  # noqa: S101 - a sha256 always gives one
            head = parse.headers(fetched.raw)
            batch = self._batch(run)
            with self._session() as session:
                item_id = session.mail_by_stable_id(c.id, sid)
                if item_id is None:
                    item_id = session.add_mail(
                        NewMail(
                            c.id,
                            c.scope_id,
                            sid,
                            sha,
                            head.message_id,
                            ADAPTER_VERSION,
                            batch,
                            meta.internal_date,
                            head.sender,
                            head.recipients,
                            head.cc,
                            head.subject,
                            head.date,
                            meta.size or len(fetched.raw),
                            backfill,
                            head.in_reply_to,
                            head.references,
                        ),
                        head.subject or "(no subject)",
                        f"mail:{c.name}",
                        self.instance.attribution(ACTOR),
                    )
                    inbox = mailbox.upper() == INBOX
                    session.add_triage(
                        Triage(
                            item_id,
                            c.id,
                            PENDING,
                            placed=False,
                            categorise=inbox,
                            tidy=inbox and (tidy or not backfill),
                            seen=SEEN in meta.flags,
                        ),
                        meta.internal_date or head.date or self._now(),
                    )
                    run.new += 1
                session.add_location(c.id, mailbox, uidvalidity, meta.uid, item_id)
                if advance:
                    session.set_last_uid(c.id, mailbox, meta.uid)

    # ── reading mail (MIN-008, MIN-014) ─────────────────────────────────────
    def mails(
        self,
        scope_id: int | None,
        connection_id: int | None,
        page: int,
        category: str | None = None,
    ) -> tuple[list[MailRecord], int]:
        scopes = None if scope_id is None else [scope_id]
        with self._session() as session:
            total = session.count_mails(scopes, connection_id, category)
            rows = session.mails(scopes, connection_id, max(page, 0) * PAGE, PAGE, category)
        return rows, total

    def triages(self, item_ids: list[int]) -> dict[int, Triage]:
        with self._session() as session:
            found = {i: session.triage(i) for i in item_ids}
        return {i: v for i, v in found.items() if v is not None}

    def _record(self, item_id: int) -> MailRecord:
        with self._session() as session:
            found = session.get_mail(item_id)
        if found is None:
            raise ActionRefused("there is no such mail")
        return found

    def summary_of(self, item_id: int) -> dict[str, Any]:
        """What a model is told about one mail (MTR-002)."""
        return self._summary(self._record(item_id))

    def offers(self, mail: MailRecord) -> of.Offers | None:
        """What a mail offers a todo's steps (TDO-013); ``None`` when it cannot be read."""
        try:
            raw = self._objects().get(mail.sha256)
        except ObjectIntegrityError:
            log.warning("mail %s: raw message not readable for its links", mail.item_id)
            return None
        places = [a.index for a in parse.attachments(raw)]
        return of.offers(parse.for_reading(raw), mail.sender, places)

    def told_with_links(self, item_id: int) -> tuple[dict[str, Any], of.Offers | None]:
        """What a model that writes steps is told about a mail, and what its numbers stand for
        (MTR-046)."""
        mail = self._record(item_id)
        return self._told(mail, self._summary(mail))

    def _told(
        self, mail: MailRecord, summary: dict[str, Any]
    ) -> tuple[dict[str, Any], of.Offers | None]:
        found = self.offers(mail)
        return (summary, None) if found is None else (tr.with_links(summary, found), found)

    @staticmethod
    def _details(raw: object, mail: of.Offers | None) -> dict[str, Any]:
        """A written todo's details that pass their check, with its values to copy and what its
        steps offer looked up in the mail (MTR-019, MTR-054, TDO-014)."""
        if not isinstance(raw, dict):
            return {}
        given = cast("dict[str, Any]", raw)
        details = clean_details({k: v for k, v in given.items() if k not in ("actions", "copy")})
        values = of.copyable(given.get("copy"), mail)
        if values:
            details["copy"] = values
        steps = details.get("steps")
        if mail is not None and steps:
            actions = of.step_actions(steps, given.get("actions"), mail)
            if any(actions):
                details["actions"] = [
                    [{"kind": a.kind.value, "value": a.value} for a in step] for step in actions
                ]
        return details

    def raw(self, item_id: int) -> bytes:
        return self._objects().get(self._record(item_id).sha256)

    def searchable(self, mail: MailRecord) -> tuple[str, tuple[str, ...]]:
        """A mail's text as shown on its page and its attachments' names (SRH-011).

        Never HTML markup, the raw message or attachment contents. Empty when the raw message
        cannot be read.
        """
        try:
            raw = self._objects().get(mail.sha256)
        except ObjectIntegrityError:  # a missing object leaves only the headers searchable
            log.warning("mail %s: raw message not readable for search", mail.item_id)
            return "", ()
        names = tuple(a.filename for a in parse.attachments(raw) if a.filename)
        return parse.text(raw), names

    def view(self, item_id: int) -> MailView:
        mail = self._record(item_id)
        raw = self._objects().get(mail.sha256)
        with self._session() as session:
            c = session.get_mail_connection(mail.connection_id)
            locations = session.locations(item_id)
            batch = session.batch(mail.batch_id)
            scope = session.get_scope(mail.scope_id)
            triage = session.triage(item_id)
            action_ids = session.mail_action_ids(item_id)
            waiting = session.waiting_actions(item_id=item_id)
            actions = [a for a in (session.get_action(i) for i in action_ids) if a is not None]
        return MailView(
            mail,
            c.name if c else "?",
            c is None or c.removed_at is not None,
            scope.name if scope else "?",
            locations,
            batch,
            parse.text(raw),
            parse.attachments(raw),
            triage,
            tuple(actions),
            tuple(waiting),
            tuple(self.instance.todos.following(item_id)),
            tuple(self.instance.archive.documents_from(item_id)),
            scope.id if scope else None,
            tuple(parse.for_reading(raw)),
            c.webmail if c else "",
            c.user if c else "",
        )

    # ── the Mail shelf (MTR-021 to MTR-023) ────────────────────────────────
    def shelf(self, scope_ids: list[int] | None = None) -> list[Shelved]:
        """Every placed mail with its folder, newest first; noise has the folder ``None``."""
        with self._session() as session:
            rows = session.shelf(scope_ids)
            away = session.put_away_ids()
            waiting = {w.item_id for w in session.reply_waits(None, (wt.WAITING,))}
        return [
            self._shelved(mail, triage, mail.item_id in away, mail.item_id in waiting)
            for mail, triage in rows
            if triage is None or triage.placed
        ]

    def shelved(self, item_id: int) -> Shelved:
        mail = self._record(item_id)
        with self._session() as session:
            triage = session.triage(item_id)
            away = item_id in session.put_away_ids()
            wait = session.reply_wait(item_id)
        return self._shelved(mail, triage, away, wait is not None and wait.state == wt.WAITING)

    def _shelved(
        self, mail: MailRecord, triage: Triage | None, away: bool, waiting: bool = False
    ) -> Shelved:
        following = self.instance.todos.following(mail.item_id)
        todos = [t for t in following if not t.closed]
        category = triage.category if triage else None
        review = triage is not None and triage.review is not None
        found = sh.folder(
            category,
            triaged=triage is not None and triage.state == DONE,
            review=review,
            open_todo=bool(todos),
            todo_done=any(t.state is TodoState.DONE for t in following),
            no_todo=not following,
            put_away=away,
            waiting=waiting,
        )
        card = todos[0].title if todos else (sh.REVIEW_CARD if review and not category else None)
        gist = triage.gist if triage else None
        at = mail.internal_date or mail.sent_at or mail.imported_at
        card_id = f"todo:{todos[0].item_id}" if todos else None
        sent = triage is not None and not triage.categorise
        line = gist or mail.subject or "(no subject)"
        days = [self.instance.todos.on_today_from(t) for t in todos]
        later = None if review or None in days else min((d for d in days if d), default=None)
        return Shelved(mail, found, line, card, at, card_id, sent, later)

    def noise_count(self, rows: list[Shelved]) -> int:
        """How many of ``rows`` are noise from the last 7 days (MTR-021, D4)."""
        since = self._now() - timedelta(days=sh.NOISE_DAYS)
        return sum(1 for r in rows if r.folder is None and r.at >= since)

    def put_away(self, by: str, item_id: int) -> None:
        """Read it, put it away; its mailbox follows (MTR-023, MTR-063)."""
        self._put_away(by, item_id)
        self._inbox_follows([item_id])

    def _put_away(self, by: str, item_id: int) -> None:
        found = self.shelved(item_id)
        if found.folder == sh.NEEDS_YOU:
            raise ShelfRefused("has_card")
        if found.folder != sh.FOR_READING:
            raise ShelfRefused("not_for_reading")
        with self._session() as session:
            session.put_mail_away(item_id, self._now(), by)
        self._audit(
            by, "mail-put-away", "mail.put_away", {"title": found.mail.subject}, str(item_id)
        )

    def put_all_away(self, by: str, item_ids: list[int]) -> list[int]:
        """Put all away (MTR-042): each listed mail that is for reading; the rest is skipped."""
        done: list[int] = []
        for item_id in dict.fromkeys(item_ids):
            try:
                self._put_away(by, item_id)
            except ActionRefused:
                continue
            done.append(item_id)
        self._inbox_follows(done)
        return done

    def take_back(self, by: str, item_id: int) -> None:
        """Undo putting a mail away, in its mailbox too (MTR-023, MTR-063)."""
        mail = self._record(item_id)
        with self._session() as session:
            was = session.take_mail_back(item_id)
        if was:
            try:
                self._inbox_back(by, item_id)
            except UndoRefused:
                log.info("mail %s goes back to its inbox at the next check", item_id)
            self._audit(
                by, "mail-taken-back", "mail.taken_back", {"title": mail.subject}, str(item_id)
            )

    # ── the mailbox follows (MTR-063, MTR-064) ─────────────────────────────
    def _inbox_follows(self, item_ids: list[int]) -> None:
        """Move mail just put away out of its inbox. What fails here waits for the next check."""
        wanted = set(item_ids)
        for c in self.connections():
            if not (c.tidy and self.here(c)):
                continue
            with self._session() as session:
                due = [d for d in session.left_in_inbox(c.id) if d[0] in wanted]
            if not due:
                continue
            run = _Run(c)
            try:
                with self.source.connect(c.settings()) as conn:
                    run.caps = conn.capabilities()
                with self._writing():
                    for item_id, by in due:
                        self._leave_inbox(run, item_id, by)
            except MailError:
                log.info("mail put away in %s moves at the next check", c.name)

    def _catch_up(self, run: _Run) -> None:
        """Mail put away or taken back while the server was away moves now. A refusal is said
        once (MBX-008)."""
        with self._session() as session:
            due = session.left_in_inbox(run.connection.id)
            back = session.left_out_of_inbox(run.connection.id)
        for item_id, actor in back:
            try:
                self._inbox_back(actor.removeprefix("user:"), item_id)
            except UndoRefused as exc:
                run.failed += 1
                run.errors.append(str(exc))
                self._followed(item_id, False)
        for item_id, by in due:
            try:
                self._leave_inbox(run, item_id, by)
            except Unreachable:
                return
            except MailError as exc:
                run.failed += 1
                run.errors.append(str(exc))
                self._followed(item_id, True)

    def _leave_inbox(self, run: _Run, item_id: int, by: str) -> None:
        """Mark a mail put away read and move it, as the user who put it away."""
        assistant = self.instance.assistant
        with self._session() as session:
            found = session.triage(item_id)
            ids = session.mail_action_ids(item_id)
        if found is None:
            return
        for action in (assistant.action(i) for i in ids):
            if action.state is State.PROPOSED and action.tool in (tr.MARK_READ, tr.MOVE):
                assistant.dismiss(by, action.id)
        scope_id = self.instance.scopes.item(item_id).scope_id
        move = {"mail": item_id, "to": tr.COMPLETED}
        actor = f"user:{by}"
        try:
            if not (found.seen or self._marked_read(item_id)):
                self._request(
                    run, tr.MARK_READ, scope_id, {"mail": item_id}, "", (), item_id, actor
                )
            if "MOVE" in run.caps:
                self._request(run, tr.MOVE, scope_id, move, "", (), item_id, actor)
        except MessageNotFound:
            log.info("mail %s left the inbox in another mail app", item_id)
        self._followed(item_id, True)

    def _marked_read(self, item_id: int) -> bool:
        with self._session() as session:
            ids = session.mail_action_ids(item_id)
        actions = [self.instance.assistant.action(i) for i in ids]
        return any(a.tool == tr.MARK_READ and a.state is State.APPLIED for a in actions)

    def _followed(self, item_id: int, done: bool) -> None:
        with self._session() as session:
            found = session.triage(item_id)
            if found is not None and found.completed != done:
                session.save_triage(dataclasses.replace(found, completed=done))

    def _inbox_back(self, by: str, item_id: int) -> None:
        """Undo what putting a mail away did in its mailbox, newest first."""
        assistant = self.instance.assistant
        with self._session() as session:
            ids = session.mail_action_ids(item_id)
            boxes = {loc.mailbox.upper() for loc in session.locations(item_id)}
        for action in (assistant.action(i) for i in sorted(ids, reverse=True)):
            if action.state is not State.APPLIED or action.actor == ASSISTANT:
                continue
            if action.tool == tr.MARK_READ or (action.tool == tr.MOVE and INBOX not in boxes):
                try:
                    assistant.undo(by, action.id)
                except UndoRefused as exc:
                    if NOT_FOUND not in str(exc):
                        raise
                    log.info("mail %s was moved in another mail app", item_id)
        self._followed(item_id, False)

    def attachment(self, item_id: int, index: int) -> tuple[parse.Attachment, bytes]:
        found = parse.attachment(self.raw(item_id), index)
        if found is None:
            raise ActionRefused("there is no such attachment")
        return found

    # ── health (HLT-010) ────────────────────────────────────────────────────
    def health_rows(self) -> list[HealthRow]:
        now = self._now()
        with self._session() as session:
            counts = session.mail_counts()
            connections = session.list_mail_connections()
        rows: list[HealthRow] = []
        for c in connections:
            here = self.here(c)
            state = (c.state or "not checked yet") if here else NOT_HERE
            since = c.last_success_at or c.created_at
            behind = here and now - since > timedelta(hours=BEHIND_HOURS)
            rows.append(HealthRow(c, here, state, behind, counts.get(c.id, 0)))
        return rows

    def unreachable(self) -> list[MailConnectionRecord]:
        return [
            c
            for c in self.connections()
            if self.here(c) and c.state is not None and c.state != "reachable"
        ]

    # ── mailbox action settings (CON-012) ───────────────────────────────────
    def _label_support(self, c: MailConnectionRecord, caps: frozenset[str]) -> str:
        """What the connection test says about labels (CON-012.c, MBX-004.c)."""
        if c.label_mode == tr.LABELS_OFF:
            return "labels off"
        if c.label_mode == tr.LABEL_MAILBOXES:
            if {"MOVE", "UIDPLUS"} <= caps:
                return "labels as mailboxes"
            return "labels as mailboxes need MOVE and UIDPLUS"
        # Checking keywords takes a writing session, so only once tidying is on (MBX-001.c).
        ok = self._probe_keywords(c) if c.tidy else c.keywords_ok
        if ok is None:
            return "label support unknown"
        return "labels as keywords" if ok else "this server can't keep labels as keywords"

    def _probe_keywords(self, c: MailConnectionRecord) -> bool | None:
        """Whether the server keeps new keywords, from ``PERMANENTFLAGS`` of ``INBOX``."""
        try:
            with self.source.write(c.settings(), self._allowed(c)) as writer:
                ok: bool | None = writer.select(INBOX).keywords
        except MailError:
            ok = None
        with self._session() as session:
            session.set_mail_keywords_ok(c.id, ok)
        return ok

    def set_tidy(
        self,
        by: str,
        connection_id: int,
        on: bool,
        label_mode: str,
        label_prefix: str,
        completed_folder: str,
    ) -> None:
        """Save the mailbox action settings; turning tidying on checks the server first."""
        c = self._editable(connection_id)
        try:
            fields = check_tidy(label_mode, label_prefix, completed_folder)
        except Rejected as exc:
            raise ActionRefused(str(exc)) from None
        changed = dataclasses.replace(
            c,
            label_mode=fields.label_mode,
            label_prefix=fields.label_prefix,
            completed_folder=fields.completed_folder,
        )
        if on:
            try:
                with self.source.connect(c.settings()) as conn:
                    boxes = conn.mailboxes()
            except MailError as exc:
                raise ActionRefused(f"{c.name}: {self._failure(c, exc).message}") from None
            if completed_mailbox(boxes, fields.completed_folder) is None:
                raise ActionRefused(
                    f"the completed folder {fields.completed_folder} was not found on {c.name}"
                )
            if fields.label_mode == tr.KEYWORDS:
                self._probe_keywords(changed)
        at = self.instance.attribution(f"user:{by}")
        with self._session() as session:
            session.set_mail_tidy(c.id, on, fields, at)
            session.add_event(
                at,
                "mail-tidy",
                "mailbox.tidy_on" if on else "mailbox.tidy_off",
                {
                    "name": c.name,
                    "labels": fields.label_mode,
                    "prefix": fields.label_prefix or None,
                    "completed": fields.completed_folder,
                },
                c.name,
            )

    # ── triage (MTR-001 to MTR-006) ─────────────────────────────────────────
    def _triage_run(self, run: _Run) -> None:
        """Place and triage up to 50 mails, oldest first, then request their actions."""
        c = run.connection
        with self._session() as session:
            due = session.triage_due(c.id, tr.BATCH)
            waiting = session.waiting_actions(c.id)
            moves = c.tidy and bool(session.left_in_inbox(c.id) or session.left_out_of_inbox(c.id))
        if due or waiting or moves:
            with self._writing():
                if moves:
                    self._catch_up(run)
                self._release_waiting(run, waiting)
                for found in due:
                    self._triage_one(run, found)
            with self._session() as session:
                run.left = len(session.triage_due(c.id, None))
        with self._session() as session:
            follow = session.followups_due(c.id, tr.BATCH)
        for found in follow:
            self._follow_up(found)
        self._waits(run)

    @contextmanager
    def _writing(self) -> Generator[None]:
        """Writing sessions opened during a run are shared by its actions, then closed."""
        if self._writers is not None:
            yield
            return
        self._writers, self._stack = {}, ExitStack()
        try:
            yield
        finally:
            stack = self._stack
            self._writers, self._stack = None, None
            stack.close()

    def _summary(self, mail: MailRecord) -> dict[str, Any]:
        raw = self._objects().get(mail.sha256)
        found = [(a.filename, a.mime) for a in parse.attachments(raw)]
        return tr.summary(
            mail.sender,
            mail.recipients,
            mail.cc,
            mail.subject,
            mail.sent_at or mail.internal_date,
            found,
            parse.text(raw),
        )

    def _triage_one(self, run: _Run, found: Triage) -> None:
        c = run.connection
        with self._session() as session:
            mail = session.get_mail(found.item_id)
        if mail is None:
            with self._session() as session:
                session.save_triage(dataclasses.replace(found, state=DONE))
            return
        summary = self._summary(mail)
        if not found.placed:
            placed = self.instance.scopes.place(
                ACTOR, mail.item_id, tr.item_text(summary), c.scope_id
            )
            if placed.waiting:
                with self._session() as session:
                    session.save_triage(
                        dataclasses.replace(found, state=WAITING, review=placed.review)
                    )
                return
            found = dataclasses.replace(found, placed=True, review=None)
        if not found.categorise:
            with self._session() as session:
                session.save_triage(dataclasses.replace(found, state=DONE))
                if self.follow_up_days() is not None:
                    sent = mail.sent_at or mail.internal_date or self._now()
                    session.add_reply_wait(mail.item_id, c.id, sent)
            return
        scope_id = self.instance.scopes.item(mail.item_id).scope_id
        context = self.instance.scopes.context(
            scope_id, tr.MAIL_TRIAGE.context_tokens, tr.MAIL_TRIAGE.name
        ).text
        data = self.instance.tuning.request(
            tr.MAIL_TRIAGE.name, scope_id, {"mail": summary, "scope_context": context}
        )
        gateway = self.instance.llm.gateway
        now = self._now()
        try:
            outcome = gateway.call(tr.MAIL_TRIAGE.name, data, ACTOR)
        except GatewayError as exc:
            with self._session() as session:
                session.save_triage(
                    dataclasses.replace(found, state=DONE, review=exc.kind, triaged_at=now)
                )
            run.triaged += 1
            self._calendar_events(mail, scope_id, sorted_=False)
            return
        if not isinstance(outcome, Answered):
            with self._session() as session:
                session.save_triage(
                    dataclasses.replace(found, state=WAITING, review=outcome.reason)
                )
            return
        category = outcome.output.get("category")
        confidence = round(float(outcome.output.get("confidence", 0)) * PER_MILLE)
        threshold = gateway.threshold_pm()
        review: str | None = None
        if category not in tr.CATEGORIES:
            review = "invalid category"
        elif confidence < threshold:
            review = "low confidence"
        chosen = None if review else str(category)
        reason = str(outcome.output.get("reason", "")).strip() or None
        answered: str | None = None
        if chosen is not None:
            # Below its value's bar, an answer gets the value's fallback (TUN-003, MTR-015).
            settled = self.instance.tuning.settle(
                tr.MAIL_TRIAGE.name, chosen, confidence, threshold
            )
            chosen, answered = settled.value, settled.replaced
            reason = settled.reason or reason
        found = dataclasses.replace(
            found,
            state=DONE,
            category=chosen,
            extract=DUE if _extracts(chosen, tr.gist(outcome.output)) else None,
            file=DUE if chosen in (tr.FYI, tr.ACTION, tr.DOCUMENT) else None,
            confidence_pm=confidence,
            reason=reason,
            answered=answered,
            review=review,
            gist=tr.gist(outcome.output),
            record=tr.record(outcome.output),
            call_id=outcome.call_id,
            model=outcome.model,
            triaged_at=now,
        )
        with self._session() as session:
            session.save_triage(found)
        run.triaged += 1
        if chosen is None:
            self._calendar_events(mail, scope_id, sorted_=False)
        if found.category and found.tidy and c.tidy:
            self._tidy(run, mail.item_id, scope_id, found)

    def _why(self, found: Triage) -> str:
        """The reason on a mail's proposals and files: the model's own words, in the person's
        language, without the internal category."""
        return (found.reason or "").strip() or tr.reason("none", self.instance.language())

    def _tidy(self, run: _Run, item_id: int, scope_id: int, found: Triage) -> None:
        """Request the mailbox tools for a category under the scope's autonomy (MTR-006)."""
        c = run.connection
        assert found.category is not None  # noqa: S101 - only categorised mail is tidied
        with self._session() as session:
            if all(loc.mailbox.upper() != INBOX for loc in session.locations(item_id)):
                return  # it left the inbox in another mail app before it was sorted (MTR-065)
        scope = self.instance.scopes.scope(scope_id)
        why = self._why(found)
        calls = (found.call_id,) if found.call_id else ()
        for step in tr.plan(found.category, scope.name):
            inputs = step.inputs(item_id)
            needs: str | None = None
            if step.tool == tr.LABEL:
                if c.label_mode == tr.LABELS_OFF:
                    continue
                if c.label_mode == tr.KEYWORDS:
                    ok = c.keywords_ok
                    if ok is None:
                        ok = self._probe_keywords(c)
                    if ok is False:
                        continue
                else:
                    if not {"MOVE", "UIDPLUS"} <= run.caps:
                        continue
                    box = c.label_prefix + str(step.label)
                    needs = None if box in run.names else box
            elif step.tool == tr.MARK_READ:
                if found.seen:
                    continue
            elif step.tool == tr.MOVE and "MOVE" not in run.caps:
                continue
            if needs is not None:
                self._wait(run, item_id, scope_id, step.tool, inputs, why, needs, calls)
                continue
            self._request(run, step.tool, scope_id, inputs, why, calls, item_id)

    def _request(
        self,
        run: _Run,
        tool: str,
        scope_id: int,
        inputs: dict[str, Any],
        why: str,
        calls: tuple[str, ...],
        item_id: int,
        actor: str = ASSISTANT,
    ) -> None:
        done = self.instance.assistant.request(
            tool, scope_id, inputs, why, actor=actor, call_ids=calls, context_items=(item_id,)
        )
        if done.action_id is None:
            return
        with self._session() as session:
            session.link_mail_action(done.action_id, item_id)
        if done.state == State.APPLIED.value:
            run.applied += 1
        elif done.state == State.PROPOSED.value:
            run.proposed += 1
        elif done.state == State.FAILED.value:
            run.failed += 1
            run.errors.append(done.error or "no reason given")

    def _wait(
        self,
        run: _Run,
        item_id: int,
        scope_id: int,
        tool: str,
        inputs: dict[str, Any],
        why: str,
        mailbox: str,
        calls: tuple[str, ...],
    ) -> None:
        """An action waits for a missing mailbox, whose creation is proposed once (MBX-006)."""
        c = run.connection
        with self._session() as session:
            same = [w for w in session.waiting_actions(c.id) if w.mailbox == mailbox]
        if same:
            create_id = same[0].create_action_id
        else:
            done = self.instance.assistant.request(
                tr.CREATE,
                scope_id,
                {"connection": c.id, "mailbox": mailbox},
                tr.reason("folder", self.instance.language(), mailbox=mailbox),
                call_ids=calls,
                context_items=(item_id,),
            )
            if done.action_id is None:
                return
            create_id = done.action_id
            with self._session() as session:
                session.link_mail_action(create_id, item_id)
            run.proposed += 1
        with self._session() as session:
            session.add_waiting(item_id, c.id, scope_id, tool, inputs, why, mailbox, create_id)

    def _release_waiting(self, run: _Run, waiting: list[WaitingAction]) -> None:
        """Waiting actions whose mailbox now exists are requested (MBX-006.a)."""
        for w in waiting:
            if w.mailbox not in run.names:
                continue
            with self._session() as session:
                session.delete_waiting(w.id)
            self._request(run, w.tool, w.scope_id, dict(w.inputs), w.reason, (), w.item_id)

    # ── waiting for an answer (MTR-036 to MTR-039) ──────────────────────────
    def follow_up_days(self) -> int | None:
        """After how many days without an answer a sent mail gets its follow-up; ``None``: off."""
        with self._session() as session:
            return wt.days(session.get_setting(wt.SETTING))

    def _waits(self, run: _Run) -> None:
        """Read new sent mail, end the waits an answer came for, follow up the rest."""
        c = run.connection
        after = self.follow_up_days()
        with self._session() as session:
            checks = session.reply_waits(c.id, (wt.CHECK,), wt.BATCH) if after is not None else []
        for w in checks:
            self._check_wait(w)
        with self._session() as session:
            waiting = session.reply_waits(c.id, (wt.WAITING,))
        if not waiting:
            return
        waiting = self._answered(c.id, waiting)
        if after is None:
            return
        today = self.instance.todos.today()
        for w in waiting:
            if w.todo_action_id is None and wt.follow_up_due(
                w.sent_at.astimezone(UTC).date(), today, after
            ):
                self._follow_up_wait(w, after, today)

    def _check_wait(self, w: Wait) -> None:
        """``mail.awaits_reply`` reads a sent mail once; a waiting call is tried again (MTR-036)."""
        with self._session() as session:
            mail = session.get_mail(w.item_id)
        if mail is None:
            with self._session() as session:
                session.save_reply_wait(dataclasses.replace(w, state=wt.NONE))
            return
        scope_id = self.instance.scopes.item(mail.item_id).scope_id
        context = self.instance.scopes.context(
            scope_id, wt.MAIL_AWAITS_REPLY.context_tokens, wt.MAIL_AWAITS_REPLY.name
        ).text
        data = {"mail": self._summary(mail), "scope_context": context}
        gateway = self.instance.llm.gateway
        try:
            outcome = gateway.call(wt.MAIL_AWAITS_REPLY.name, data, ACTOR)
        except GatewayError as exc:
            with self._session() as session:
                session.save_reply_wait(dataclasses.replace(w, state=wt.NONE, reason=exc.kind))
            return
        if not isinstance(outcome, Answered):
            return
        confidence = round(float(outcome.output.get("confidence", 0)) * PER_MILLE)
        asks = outcome.output.get("asks") is True and confidence >= gateway.threshold_pm()
        ask = " ".join(str(outcome.output.get("ask", "")).split())[: tr.GIST_LIMIT] or None
        reason = str(outcome.output.get("reason", "")).strip() or None
        with self._session() as session:
            session.save_reply_wait(
                dataclasses.replace(
                    w,
                    state=wt.WAITING if asks else wt.NONE,
                    ask=ask if asks else None,
                    reason=reason,
                    call_id=outcome.call_id,
                )
            )

    def _answered(self, connection_id: int, waiting: list[Wait]) -> list[Wait]:
        """End the waits an answer came for, closing their follow-ups (MTR-037); the rest."""
        since = min(w.sent_at for w in waiting)
        with self._session() as session:
            replies = session.inbox_mails_since(connection_id, since)
            known = session.connection_message_ids(connection_id)
            sent = {w.item_id: session.get_mail(w.item_id) for w in waiting}
        left: list[Wait] = []
        for w in waiting:
            mail = sent[w.item_id]
            if mail is None:
                continue
            to = wt.addresses(mail.recipients, mail.cc)
            found = next(
                (
                    r
                    for r in replies
                    if wt.answers(
                        sent_id=mail.message_id,
                        sent_subject=mail.subject,
                        sent_to=to,
                        sent_at=w.sent_at,
                        reply_refs=wt.message_ids(r.in_reply_to, r.references),
                        reply_subject=r.subject,
                        reply_from=wt.addresses(r.sender),
                        reply_at=r.sent_at or r.internal_date or r.imported_at,
                        known=known,
                    )
                ),
                None,
            )
            if found is None:
                left.append(w)
                continue
            self._end_wait(w, wt.ANSWERED, ACTOR, answer=found.item_id)
            self._close_follow_up(w, mail)
        return left

    def _close_follow_up(self, w: Wait, mail: MailRecord) -> None:
        """An open follow-up todo is marked done by the assistant, undoable (MTR-037.c)."""
        if w.todo_action_id is None:
            return
        found = self.instance.assistant.action(w.todo_action_id)
        todo = (found.result or {}).get("todo_id")
        if not isinstance(todo, int):
            return
        if self.instance.todos.todo(todo).closed:
            return
        done = self.instance.assistant.request(
            TODO_DONE,
            self.instance.scopes.item(mail.item_id).scope_id,
            {"todo_id": todo},
            tr.reason("answered", self.instance.language(), subject=mail.subject),
            context_items=(mail.item_id,),
        )
        if done.action_id is not None:
            with self._session() as session:
                session.link_mail_action(done.action_id, mail.item_id)

    def _follow_up_wait(self, w: Wait, after: int, today: date) -> None:
        """No answer in time: one follow-up todo, due today (MTR-038)."""
        with self._session() as session:
            mail = session.get_mail(w.item_id)
        if mail is None:
            return
        scope_id = self.instance.scopes.item(mail.item_id).scope_id
        words = wt.follow_up(
            mail.subject, w.sent_at.astimezone(UTC).date(), after, self.instance.language()
        )
        inputs: dict[str, Any] = {
            **words,
            "due": today.isoformat(),
            "follows_up": mail.item_id,
            "source": wt.MAIL_AWAITS_REPLY.name,
        }
        if w.call_id:
            inputs["call_id"] = w.call_id
        done = self.instance.assistant.request(
            TODO_CREATE,
            scope_id,
            inputs,
            tr.reason("no_answer", self.instance.language(), subject=mail.subject, days=after),
            call_ids=(w.call_id,) if w.call_id else (),
            context_items=(mail.item_id,),
        )
        if done.action_id is None:
            return
        with self._session() as session:
            session.link_mail_action(done.action_id, mail.item_id)
            session.save_reply_wait(dataclasses.replace(w, todo_action_id=done.action_id))

    def _end_wait(self, w: Wait, state: str, by: str, answer: int | None = None) -> None:
        with self._session() as session:
            session.save_reply_wait(
                dataclasses.replace(
                    w, state=state, answer_item_id=answer, ended_by=by, ended_at=self._now()
                )
            )

    def waiting_for(self, item_id: int) -> Wait | None:
        """The wait of a mail, if it waits for an answer (MTR-039)."""
        with self._session() as session:
            found = session.reply_wait(item_id)
        return found if found is not None and found.state == wt.WAITING else None

    def end_wait(self, by: str, item_id: int, state: str) -> None:
        """They answered, or no answer needed: the user ends a wait (MTR-039)."""
        if state not in wt.ENDED:
            raise ActionRefused(f"there is no way to end a wait as {state}")
        found = self.waiting_for(item_id)
        if found is None:
            raise ShelfRefused("not_waiting")
        mail = self._record(item_id)
        at = self.instance.attribution(f"user:{by}")
        self._end_wait(found, state, f"user:{by}")
        with self._session() as session:
            if state == wt.NOT_NEEDED:
                session.add_episode(
                    self.instance.scopes.item(item_id).scope_id,
                    item_id,
                    f"sent mail “{mail.subject or '(no subject)'}” read as waiting for an answer",
                    f"{by} said it needs no answer",
                    Outcome.CORRECTED,
                    at,
                )
            session.add_event(
                at, "mail-wait", f"mail.wait_{state}", {"title": mail.subject}, str(item_id)
            )

    def take_back_wait(self, by: str, item_id: int) -> None:
        """Undo They answered or No answer needed: the mail waits again (MTR-039)."""
        with self._session() as session:
            found = session.reply_wait(item_id)
        if found is None or found.state not in wt.ENDED or found.ended_by != f"user:{by}":
            raise ShelfRefused("not_ended")
        mail = self._record(item_id)
        at = self.instance.attribution(f"user:{by}")
        with self._session() as session:
            session.save_reply_wait(
                dataclasses.replace(
                    found, state=wt.WAITING, answer_item_id=None, ended_by=None, ended_at=None
                )
            )
            session.add_event(
                at, "mail-wait", "mail.wait_taken_back", {"title": mail.subject}, str(item_id)
            )

    # ── follow-ups: todos and filing (MTR-010, MTR-011) ─────────────────────
    def _follow_up(self, found: Triage) -> None:
        """A triaged mail's todos and files; each step is retried while it waits."""
        with self._session() as session:
            mail = session.get_mail(found.item_id)
        if mail is None:
            with self._session() as session:
                session.save_triage(dataclasses.replace(found, extract=None, file=None))
            return
        scope_id = self.instance.scopes.item(mail.item_id).scope_id
        summary = self._summary(mail)
        # The first time, the calendar file's events are requested: with the answer about the
        # mail's todos and events, else on their own (MTR-059).
        first = found.extract == DUE or (found.extract is None and found.file == DUE)
        answered = False
        if found.extract in (DUE, LATER):
            extract, answered = self._extract(mail, scope_id, summary, found)
            with self._session() as session:
                # Re-read: extracting may have kept why the mail got no todo (MTR-010).
                found = dataclasses.replace(session.triage(mail.item_id) or found, extract=extract)
                session.save_triage(found)
        if first and not answered:
            self._calendar_events(mail, scope_id)
        if found.file in (DUE, LATER):
            found = dataclasses.replace(found, file=self._file(mail, scope_id, summary, found))
            with self._session() as session:
                session.save_triage(found)

    def _extract(
        self, mail: MailRecord, scope_id: int, summary: dict[str, Any], found: Triage
    ) -> tuple[str, bool]:
        """Todos from an action mail, as the area tunes them; an unsure answer only proposes
        them (MTR-010, MTR-016). Whether a model answered goes with the new state."""
        tuning = self.instance.tuning
        options = tuning.options(scope_id, tr.MAIL_EXTRACT_ACTIONS.name)
        if options[tr.TODO_MODE] == tr.NEVER:
            self._no_todo(mail.item_id, tr.TODOS_OFF)
            return FINISHED, False
        context = self.instance.scopes.context(
            scope_id, tr.MAIL_EXTRACT_ACTIONS.context_tokens, tr.MAIL_EXTRACT_ACTIONS.name
        ).text
        told, offers = self._told(mail, summary)
        data = tuning.request(
            tr.MAIL_EXTRACT_ACTIONS.name,
            scope_id,
            {"mail": told, "scope_context": context},
        )
        gateway = self.instance.llm.gateway
        outcome = self._read_for_todos(data)
        if outcome is None:
            self._no_todo(mail.item_id, tr.UNREAD)
            return FAILED, False
        if not isinstance(outcome, Answered):
            return LATER, False
        confidence = round(float(outcome.output.get("confidence", 0)) * PER_MILLE)
        unsure = confidence < gateway.threshold_pm()
        given = str(outcome.output.get("reason", "")).strip()
        why = given or tr.reason("needs", self.instance.language(), subject=mail.subject)
        kept = todo_entries(outcome.output, options)
        action = self._category(mail.item_id) == tr.ACTION
        if not kept and action:
            self._no_todo(mail.item_id, given or "the model found nothing to do")
        named = self._named(mail, found_events(outcome.output, confidence))
        if found.extract == LATER:  # the calendar file's events were requested at once
            named = [e for e in named if e.file is None]
        prepared = self.instance.events.prepared(scope_id, mail.item_id, named)
        made: list[int | None] = []
        for n, (title, entry) in enumerate(kept):
            if n in prepared:
                made.append(None)
                continue
            inputs: dict[str, Any] = {
                "title": title,
                "follows_up": mail.item_id,
                "source": tr.MAIL_EXTRACT_ACTIONS.name,
                "call_id": outcome.call_id,
            }
            try:
                due = parse_due(str(entry.get("due") or ""))
            except TodoRejected:
                due = None
            if due is not None:
                inputs["due"] = due.isoformat()
            details = self._details(entry.get("details"), offers)
            if details:
                inputs["details"] = details
            done = self.instance.assistant.request(
                TODO_CREATE,
                scope_id,
                inputs,
                why,
                call_ids=(outcome.call_id,),
                context_items=(mail.item_id,),
                propose=unsure,
            )
            todo = (done.result or {}).get("todo_id")
            made.append(todo if isinstance(todo, int) else None)
        self._events(mail, scope_id, named, why, (outcome.call_id,), tuple(made))
        return FINISHED, True

    def _read_for_todos(self, data: dict[str, Any]) -> Reply | None:
        """The model's answer about a mail's todos and events, asked again when it is not usable;
        ``None`` when none was (MTR-053)."""
        for _ in range(tr.READINGS):
            try:
                return self.instance.llm.gateway.call(tr.MAIL_EXTRACT_ACTIONS.name, data, ACTOR)
            except GatewayError as exc:
                log.info("reading a mail for todos failed: %s", exc.why or exc.kind)
        return None

    def _events(
        self,
        mail: MailRecord,
        scope_id: int,
        found: list[Found],
        why: str,
        call_ids: tuple[str, ...] = (),
        todos: tuple[int | None, ...] = (),
    ) -> tuple[int, ...]:
        """Request the events of a mail; their actions (MTR-031, MTR-059)."""
        source = Source(
            scope_id,
            mail.item_id,
            tr.MAIL_EXTRACT_ACTIONS.name,
            why,
            call_ids,
            self.instance.llm.gateway.threshold_pm(),
            todos,
        )
        actions = self.instance.events.from_source(source, found)
        for action_id in actions:
            with self._session() as session:
                session.link_mail_action(action_id, mail.item_id)
        return tuple(actions)

    def _in_files(self, mail: MailRecord) -> list[Found]:
        """The events in the mail's calendar files, read here (MTR-059)."""
        files = parse.calendars(self._objects().get(mail.sha256))
        if not files:
            return []
        sent = mail.sent_at or mail.internal_date or self._now()
        title = mail.subject or tr.reason("the_mail", self.instance.language())
        reading = ics_read.Reading(
            self.instance.events.zone(), sent, title, self.instance.language()
        )
        return ics_read.read(files, reading)

    def _named(self, mail: MailRecord, told: list[Found]) -> list[Found]:
        """The events of a mail: its calendar file's, completed by the answer's (MTR-061)."""
        return combined(self._in_files(mail), told)

    def _calendar_events(self, mail: MailRecord, scope_id: int, *, sorted_: bool = True) -> None:
        """The events of the calendar files alone, when no model answered about the mail; a Maybe
        for a mail that could not be sorted (MTR-059)."""
        found = self._in_files(mail)
        if not sorted_:
            found = [dataclasses.replace(e, confidence_pm=0) for e in found]
        why = tr.reason("calendar", self.instance.language(), subject=mail.subject)
        self._events(mail, scope_id, found, why)

    # ── a todo the user asks for (MTR-033) ──────────────────────────────────
    def can_make_todo(self, item_id: int) -> bool:
        """A mail without an open or done todo can get one on request (MTR-033)."""
        following = self.instance.todos.following(item_id)
        return all(t.state is TodoState.DISMISSED for t in following)

    def make_todo(self, by: str, item_id: int) -> MadeTodo:
        """Make one todo from a mail, as the user asks: the model writes it whatever the area's
        todo choices, the mail becomes an action mail and an example with it (MTR-033). The events
        the mail names go on the Calendar when it has none there (MTR-052)."""
        if not self.can_make_todo(item_id):
            raise ActionRefused("this mail has a todo")
        mail = self._record(item_id)
        with self._session() as session:
            found = session.triage(item_id)
        if found is None:
            raise ActionRefused("this mail is not triaged")
        was = found.category
        if was != tr.ACTION:
            self.set_category(by, item_id, tr.ACTION)
        scope_id = self.instance.scopes.item(item_id).scope_id
        title, inputs, answered = self._wanted(mail, scope_id)
        why = tr.reason("asked", self.instance.language(), subject=mail.subject)
        done = self.instance.assistant.request(
            TODO_CREATE,
            scope_id,
            {
                **inputs,
                "title": title,
                "follows_up": item_id,
                "source": tr.MAIL_EXTRACT_ACTIONS.name,
            },
            why,
            actor=f"user:{by}",
            context_items=(item_id,),
        )
        with self._session() as session:
            now = session.triage(item_id) or found
            session.save_triage(dataclasses.replace(now, extract=FINISHED, no_todo=None))
        self.instance.tuning.relearn(f"user:{by}", tr.MAIL_EXTRACT_ACTIONS.name, item_id)
        assert done.action_id is not None  # noqa: S101 - a user's own action is applied
        events: tuple[int, ...] = ()
        if answered is not None and not self.instance.events.following(item_id):
            todo = (done.result or {}).get("todo_id")
            made = (todo if isinstance(todo, int) else None,)
            confidence = round(float(answered.output.get("confidence", 0)) * PER_MILLE)
            named = self._named(mail, found_events(answered.output, confidence))
            events = self._events(mail, scope_id, named, why, (answered.call_id,), made)
        return MadeTodo(done.action_id, was, events)

    def unmake_todo(self, by: str, item_id: int, undo: MadeTodo) -> None:
        """Undo ``make_todo``: the todo and its events go, the mail gets its category back, and its
        example is what stands again (MTR-033.b)."""
        assistant, was = self.instance.assistant, undo.was
        wanted = ((undo.action_id, (TODO_CREATE,)), *((e, EVENT_TOOLS) for e in undo.events))
        for action_id, tools in wanted:
            action = assistant.action(action_id)
            if action.tool not in tools or action.inputs.get("follows_up") != item_id:
                raise ActionRefused("this is not made from this mail")
        for action_id in reversed(undo.events):
            if assistant.action(action_id).state is State.APPLIED:
                assistant.undo(by, action_id)
        assistant.undo(by, undo.action_id)
        if was is not None and was != tr.ACTION:
            self.set_category(by, item_id, was)
            with self._session() as session:
                found = session.triage(item_id)
                if found is not None:
                    session.save_triage(dataclasses.replace(found, extract=FINISHED))
        self.instance.tuning.relearn(f"user:{by}", tr.MAIL_EXTRACT_ACTIONS.name, item_id)

    def _wanted(
        self, mail: MailRecord, scope_id: int
    ) -> tuple[str, dict[str, Any], Answered | None]:
        """The todo the model writes for a mail the user wants one from, the subject when it
        writes none, and its whole answer (MTR-033)."""
        tuning = self.instance.tuning
        context = self.instance.scopes.context(
            scope_id, tr.MAIL_EXTRACT_ACTIONS.context_tokens, tr.MAIL_EXTRACT_ACTIONS.name
        ).text
        told, offers = self._told(mail, self._summary(mail))
        data = tuning.request(
            tr.MAIL_EXTRACT_ACTIONS.name,
            scope_id,
            {"mail": told, "scope_context": context},
        )
        index = 1 if self.instance.language() == "nl" else 0
        data["guidance"] = [*data.get("guidance", []), tr.WANTED[index]]
        fallback = check_title(mail.subject or "(no subject)")
        outcome = self._read_for_todos(data)
        if not isinstance(outcome, Answered):
            return fallback, {}, None
        kept = todo_entries(outcome.output, {tr.TODO_MAX: "1"})
        if not kept:
            return fallback, {"call_id": outcome.call_id}, outcome
        title, entry = kept[0]
        inputs: dict[str, Any] = {"call_id": outcome.call_id}
        try:
            due = parse_due(str(entry.get("due") or ""))
        except TodoRejected:
            due = None
        if due is not None:
            inputs["due"] = due.isoformat()
        details = self._details(entry.get("details"), offers)
        if details:
            inputs["details"] = details
        return title, inputs, outcome

    def _category(self, item_id: int) -> str | None:
        with self._session() as session:
            found = session.triage(item_id)
        return found.category if found is not None else None

    def _no_todo(self, item_id: int, why: str) -> None:
        """Keep why an action mail got no todo, for its page (MTR-010, MTR-016)."""
        with self._session() as session:
            found = session.triage(item_id)
            if found is not None:
                session.save_triage(dataclasses.replace(found, no_todo=why))

    def _file(self, mail: MailRecord, scope_id: int, summary: dict[str, Any], found: Triage) -> str:
        """PDFs and photos of fyi, action and document mail; other files and the text of a
        document mail (MTR-011), and the text of a mail that is itself a bill, receipt or order
        confirmation (MTR-041). Images shown in the body, like logos, are not files to keep."""
        from autodo.archive import Filed, FileSource
        from autodo.ports.ocr import ocr_type

        raw = self._objects().get(mail.sha256)
        source = {
            "from": summary["from"],
            "subject": summary["subject"],
            "date": summary["date"],
            "text": summary["text"][:1000],
        }
        document = found.category == tr.DOCUMENT
        why = self._why(found)
        calls = (found.call_id,) if found.call_id else ()
        files: list[FileSource] = []
        pdfs = 0
        for a in parse.attachments(raw):
            kind = ocr_type(a.mime, a.filename)
            keep = kind == PDF or (kind is not None and not a.inline)
            pdfs += keep
            if kind is not None and not keep:
                continue  # an image shown in the body, like a logo, in any mail (MTR-011.d)
            if not (keep or document):
                continue
            got = parse.attachment(raw, a.index)
            if got is None:
                continue
            data = got[1]
            key = f"{a.index}:{hashlib.sha256(data).hexdigest()}"
            files.append(FileSource(mail.item_id, key, a.filename, a.mime, data, source))
        if (document or found.record) and not pdfs:
            body = summary["text"]
            name = f"{mail.subject or 'mail'}.txt"
            files.append(
                FileSource(
                    mail.item_id, "body", name, "text/plain", body.encode(), source, text=body
                )
            )
        self._import_statements(mail, raw, scope_id, why, calls)
        archive = self.instance.archive
        for f in files:
            state, _ = archive.file(ACTOR, scope_id, f, why, calls)
            if state is Filed.WAITING:
                return LATER
        return FINISHED

    def _import_statements(
        self, mail: MailRecord, raw: bytes, scope_id: int, why: str, calls: tuple[str, ...]
    ) -> None:
        """Each attachment the ledger reads as a bank statement is imported (MTR-014): XML for
        CAMT.053, text for MT940. PDFs and images are never offered."""
        ledger = self.instance.ledger
        for a in parse.attachments(raw):
            name = (a.filename or "").lower()
            mime = a.mime.lower()
            if not (
                "xml" in mime or mime in _STATEMENT_TYPES or name.endswith(_STATEMENT_SUFFIXES)
            ):
                continue
            got = parse.attachment(raw, a.index)
            if got is None:
                continue
            name = a.filename or "statement.xml"
            action_id = ledger.from_mail(scope_id, mail.item_id, name, got[1], why, calls)
            if action_id is not None:
                with self._session() as session:
                    session.link_mail_action(action_id, mail.item_id)

    # ── follow-up done: the mail is completed (MTR-012) ─────────────────────
    def todo_changed(self, todo_id: int, closed: bool) -> None:
        """Closing a todo that puts its mail away completes the mail (MTR-012)."""
        if not closed:
            return
        todos = self.instance.todos
        for item_id in todos.followed_items(todo_id):
            self._complete(item_id)

    def _complete(self, item_id: int) -> None:
        with self._session() as session:
            found = session.triage(item_id)
            mail = session.get_mail(item_id)
            c = None if mail is None else session.get_mail_connection(mail.connection_id)
            boxes = {loc.mailbox.upper() for loc in session.locations(item_id)}
        if found is None or mail is None or c is None or INBOX not in boxes:
            return
        if self.shelved(item_id).folder != sh.PUT_AWAY:
            return
        if found.completed or found.corrected:
            return
        if not (found.tidy and c.tidy and self.here(c)):
            return
        with self._session() as session:
            session.save_triage(dataclasses.replace(found, completed=True))
        run = _Run(c)
        try:
            with self.source.connect(c.settings()) as conn:
                run.boxes = conn.mailboxes()
                run.caps = conn.capabilities()
        except MailError:
            log.info("completing a mail of %s waits: the server can't be reached", c.name)
            with self._session() as session:
                session.save_triage(dataclasses.replace(found, completed=False))
            return
        scope_id = self.instance.scopes.item(item_id).scope_id
        why = tr.reason("done", self.instance.language())
        calls = (found.call_id,) if found.call_id else ()
        with self._writing():
            if not found.seen:
                self._request(run, tr.MARK_READ, scope_id, {"mail": item_id}, why, calls, item_id)
            if "MOVE" in run.caps:
                inputs = {"mail": item_id, "to": tr.COMPLETED}
                self._request(run, tr.MOVE, scope_id, inputs, why, calls, item_id)

    # ── moved back in another mail app (MTR-013) ────────────────────────────
    def _moved_back(self, session: SqliteSession, item_id: int) -> None:
        """A mail found in ``INBOX`` again after an applied move out of it is a correction."""
        found = session.triage(item_id)
        if found is None or found.corrected:
            return
        if any(loc.mailbox.upper() == INBOX for loc in session.locations(item_id)):
            return
        moves = [
            a
            for a in (session.get_action(i) for i in session.mail_action_ids(item_id))
            if a is not None and a.tool == tr.MOVE and a.state is State.APPLIED
        ]
        if not moves:
            return
        move = moves[-1]
        if move.actor != ASSISTANT:
            return
        at = self.instance.attribution(ACTOR)
        item = session.get_item(item_id)
        title = item.title if item else f"mail {item_id}"
        session.add_episode(
            move.scope_id,
            item_id,
            f"mail “{title}” moved back to INBOX after action {move.id}",
            f"a user moved it back in another mail app; before that: "
            f"{tr.IN_WORDS[found.category or tr.REVIEW]}",
            Outcome.CORRECTED,
            at,
        )
        session.save_triage(dataclasses.replace(found, corrected=True))
        session.delete_waiting_for_item(item_id)

    # ── archived or moved back in another mail app (MTR-065, MTR-066) ───────
    def _left_elsewhere(
        self, conn: MailConnection, connection_id: int, mailbox: str, uidvalidity: int
    ) -> None:
        """Known mail whose message is gone from the inbox is put away (MTR-065)."""
        with self._session() as session:
            known = session.locations_in(connection_id, mailbox)
        if not known:
            return
        first = min((loc.uid for _, loc in known if loc.uidvalidity == uidvalidity), default=None)
        present = set(conn.uids_from(first)) if first is not None else set[int]()
        gone = [k for k in known if k[1].uidvalidity != uidvalidity or k[1].uid not in present]
        still = {k[0] for k in set(known) - set(gone)}
        for item_id in dict.fromkeys(i for i, _ in gone):
            if item_id not in still:
                self._away_elsewhere(item_id)
            with self._session() as session:
                for i, loc in gone:
                    if i == item_id:
                        session.remove_uid(connection_id, loc)

    def _away_elsewhere(self, item_id: int) -> None:
        mail = self.shelved(item_id)
        with self._session() as session:
            found = session.triage(item_id)
            if found is None or not found.categorise:
                return
            at = self.instance.attribution(ACTOR)
            for action in (session.get_action(i) for i in session.mail_action_ids(item_id)):
                if action is not None and action.tool in (tr.MARK_READ, tr.LABEL, tr.MOVE):
                    session.transition(action.id, State.PROPOSED, State.DISMISSED, at)
            session.delete_waiting_for_item(item_id)
            if mail.folder in (None, sh.PUT_AWAY):
                return
            session.put_mail_away(item_id, self._now(), ACTOR)
            facts: Facts = {"title": mail.mail.subject}
            session.add_event(at, "mail-put-away", "mail.left_inbox", facts, str(item_id))

    def _back_in_inbox(self, session: SqliteSession, item_id: int) -> None:
        """A mail put away that is found in the inbox again is for reading again (MTR-066)."""
        if any(loc.mailbox.upper() == INBOX for loc in session.locations(item_id)):
            return
        mail, found = session.get_mail(item_id), session.triage(item_id)
        if mail is None or found is None or not session.take_mail_back(item_id):
            return
        session.save_triage(dataclasses.replace(found, completed=False))
        at = self.instance.attribution(ACTOR)
        facts: Facts = {"title": mail.subject}
        session.add_event(at, "mail-taken-back", "mail.back_in_inbox", facts, str(item_id))

    # ── correcting the category (MTR-008) ───────────────────────────────────
    def set_category(self, by: str, item_id: int, category: str) -> None:
        """A user sets a mail's category: an episode, an example, and new proposals (MTR-008)."""
        if category not in tr.CATEGORIES:
            raise ActionRefused("choose noise, fyi, action or document")
        mail = self._record(item_id)
        with self._session() as session:
            found = session.triage(item_id)
            c = session.get_mail_connection(mail.connection_id)
        if found is None or c is None:
            raise ActionRefused("this mail is not triaged")
        if found.category == category:
            return
        at = self.instance.attribution(f"user:{by}")
        old, was = found.category or tr.REVIEW, found.reason or ""
        found = dataclasses.replace(
            found,
            state=DONE,
            placed=True,
            category=category,
            review=None,
            reason=tr.reason(f"set.{category}", self.instance.language()),
            triaged_at=at.at,
            extract=found.extract or (DUE if _extracts(category, found.gist) else None),
            file=found.file or (DUE if category in (tr.FYI, tr.ACTION, tr.DOCUMENT) else None),
        )
        with self._session() as session:
            session.add_episode(
                self.instance.scopes.item(item_id).scope_id,
                item_id,
                f"mail “{mail.subject or '(no subject)'}”: {tr.IN_WORDS[old]}",
                f"{by} said: {tr.IN_WORDS[category]}. Already learned for mail like this one",
                Outcome.CORRECTED,
                at,
            )
            session.save_triage(found)
            session.add_event(
                at,
                "mail-category",
                "mail.category",
                {"title": mail.subject, "old": old, "category": category, "reason": was},
                str(item_id),
            )
            action_ids = session.mail_action_ids(item_id)
        self.instance.tuning.remember(
            at.actor,
            self.instance.scopes.item(item_id).scope_id,
            tr.MAIL_TRIAGE.name,
            item_id,
            {"mail": self._summary(mail)},
            category,
        )
        self._propose_again(by, item_id, action_ids, found, c, "the category was corrected")

    # ── always put mail like this away (MTR-044) ────────────────────────────
    def always_away(self, by: str, item_id: int) -> AlwaysAway:
        """Put a mail for reading away for good: it becomes noise, which autodo learns (MTR-044)."""
        found = self.shelved(item_id)
        if found.folder == sh.NEEDS_YOU:
            raise ShelfRefused("has_card")
        with self._session() as session:
            triage = session.triage(item_id)
        if found.folder != sh.FOR_READING or triage is None:
            raise ShelfRefused("not_for_reading")
        return self._to_noise(by, item_id, AlwaysAway(triage.category or tr.FYI, (), False))

    def answer_nothing(self, by: str, item_id: int) -> AlwaysAway:
        """Answer that a mail needing review is nothing: it becomes noise (MTR-030, MTR-047)."""
        with self._session() as session:
            triage = session.triage(item_id)
        if triage is None or triage.review is None or triage.category is not None:
            raise ActionRefused("this mail does not need review")
        undo = AlwaysAway(None, (), False, triage.review, triage.reason)
        return self._to_noise(by, item_id, undo)

    def _to_noise(self, by: str, item_id: int, undo: AlwaysAway) -> AlwaysAway:
        """Make a mail noise; ``undo`` gets the actions and the example it had before."""
        with self._session() as session:
            before = tuple(session.mail_action_ids(item_id))
        had = self.instance.tuning.example_of(tr.MAIL_TRIAGE.name, item_id) is not None
        self.set_category(by, item_id, tr.NOISE)
        return dataclasses.replace(undo, before=before, had_example=had)

    def always_away_undo(self, by: str, item_id: int, undo: AlwaysAway) -> None:
        """Undo ``always_away`` or ``answer_nothing``: the press's applied mailbox actions are
        undone, newest first, the category or the need for review comes back, and the example it
        stored is forgotten (MTR-044, MTR-047)."""
        if undo.was is None and undo.review is None:
            raise ActionRefused("this mail had no category and no question")
        assistant = self.instance.assistant
        with self._session() as session:
            found = session.triage(item_id)
            ids = [i for i in session.mail_action_ids(item_id) if i not in undo.before]
        if found is None or found.category != tr.NOISE:
            raise ActionRefused("this mail is not put away for good")
        for action_id in sorted(ids, reverse=True):
            if assistant.action(action_id).state is State.APPLIED:
                assistant.undo(by, action_id)
        if undo.was is None:
            self._review_again(by, item_id, undo)
        else:
            self.set_category(by, item_id, undo.was)
        if not undo.had_example:
            example = self.instance.tuning.example_of(tr.MAIL_TRIAGE.name, item_id)
            if example is not None:
                self.instance.tuning.forget(by, example.id)

    def _review_again(self, by: str, item_id: int, undo: AlwaysAway) -> None:
        """The mail asks its question again, as before ``answer_nothing`` (MTR-047)."""
        mail = self._record(item_id)
        with self._session() as session:
            found = session.triage(item_id)
            c = session.get_mail_connection(mail.connection_id)
        if found is None or c is None:
            raise ActionRefused("this mail is not triaged")
        old = found.category or tr.REVIEW
        found = dataclasses.replace(found, category=None, review=undo.review, reason=undo.reason)
        at = self.instance.attribution(f"user:{by}")
        with self._session() as session:
            session.add_episode(
                self.instance.scopes.item(item_id).scope_id,
                item_id,
                f"mail “{mail.subject or '(no subject)'}”: {tr.IN_WORDS[old]}",
                f"{by} took that answer back",
                Outcome.UNDONE,
                at,
            )
            session.save_triage(found)
            session.add_event(
                at,
                "mail-category",
                "mail.category",
                {"title": mail.subject, "old": old, "category": tr.REVIEW},
                str(item_id),
            )
            action_ids = session.mail_action_ids(item_id)
        self._propose_again(by, item_id, action_ids, found, c, "the answer was taken back")

    def _propose_again(
        self,
        by: str,
        item_id: int,
        action_ids: list[int],
        found: Triage,
        c: MailConnectionRecord,
        why: str,
    ) -> None:
        """Reject a mail's pending proposals and request those of its category and scope now."""
        with self._session() as session:
            others = {w.create_action_id for w in session.waiting_actions() if w.item_id != item_id}
            session.delete_waiting_for_item(item_id)
        assistant = self.instance.assistant
        for action_id in action_ids:
            action = assistant.action(action_id)
            if action.state is State.PROPOSED and action_id not in others:
                assistant.reject(by, action_id, why)
        if not (found.category and found.tidy and c.tidy and self.here(c)):
            return
        run = _Run(c)
        try:
            with self.source.connect(c.settings()) as conn:
                run.boxes = conn.mailboxes()
                run.caps = conn.capabilities()
        except MailError as exc:
            raise ActionRefused(f"{c.name}: {self._failure(c, exc).message}") from None
        self._tidy(run, item_id, self.instance.scopes.item(item_id).scope_id, found)

    def move_area(self, by: str, item_id: int, scope_id: int, *, back: bool = False) -> int:
        """Move a mail to another area with its open todos and papers (MTR-028, SCP-016).

        Its pending mailbox proposals make way for the new area's; ``back`` undoes a move.
        Returns the area it came from.
        """
        mail = self._record(item_id)
        old = self.instance.scopes.item(item_id).scope_id
        if old == scope_id:
            return old
        self.instance.scopes.move_item(by, item_id, scope_id, back=back)
        with self._session() as session:
            papers = [d.item_id for d in session.documents_from(item_id) if d.scope_id == old]
            found = session.triage(item_id)
            c = session.get_mail_connection(mail.connection_id)
            action_ids = session.mail_action_ids(item_id)
        for paper in papers:
            self.instance.archive.move(by, paper, None, area=scope_id, back=back)
        if found is not None and c is not None:
            self._propose_again(by, item_id, action_ids, found, c, "the mail moved to another area")
        return old

    # ── which area is this mail for (MTR-034, MTR-035) ─────────────────────
    def unsure_of_area(self, limit: int) -> list[tuple[MailRecord, Triage]]:
        """Mail ``scope.assign`` left in its default area unsure that needs the person: triaged
        ``action`` or ``document``, not backfilled (MTR-034). None with a single area."""
        if len(self.instance.scopes.areas()) < 2:
            return []
        found: list[tuple[MailRecord, Triage]] = []
        with self._session() as session:
            for item_id in session.mails_unsure_of_area(
                (LOW_CONFIDENCE, UNKNOWN_SCOPE), (tr.ACTION, tr.DOCUMENT), limit
            ):
                mail, triage = session.get_mail(item_id), session.triage(item_id)
                if mail is not None and triage is not None:
                    found.append((mail, triage))
        return found

    def answer_area(self, by: str, item_id: int, scope_id: int | None) -> AreaAnswer:
        """Answer which area a mail is for: another area moves it with its papers and todos
        (MTR-028), its own keeps it; ``None`` drops the question. Either way it is not asked
        again, and the area remembers the answer (MTR-035)."""
        item = self.instance.scopes.item(item_id)
        if item.needs_review is None:
            raise ActionRefused("this mail's area was answered already")
        names = {a.id: a.name for a in self.instance.scopes.areas()}
        if scope_id is not None and scope_id not in names:
            raise ActionRefused("there is no such area")
        was = AreaAnswer(item.scope_id, item.placed_by, item.needs_review)
        to = item.scope_id if scope_id is None else scope_id
        if to != item.scope_id:
            self.move_area(by, item_id, to)
        actor = f"user:{by}"
        said = "dropped the question" if scope_id is None else f"answered {names[to]}"
        with self._session() as session:
            session.place_item(item_id, to, actor if scope_id is not None else item.placed_by, None)
            session.add_episode(
                to,
                item_id,
                f"{AREA_QUESTION}“{item.title}”",
                f"{by} {said}",
                Outcome.IGNORED if scope_id is None else Outcome.ANSWERED,
                self.instance.attribution(actor),
            )
        return was

    def take_back_area(self, by: str, item_id: int, was: AreaAnswer) -> None:
        """Undo an answer of :meth:`answer_area`: the mail, its papers and todos and the
        question are back (MTR-035.a)."""
        if self.instance.scopes.item(item_id).scope_id != was.scope_id:
            self.move_area(by, item_id, was.scope_id, back=True)
        with self._session() as session:
            session.place_item(item_id, was.scope_id, was.placed_by, was.mark)

    def decide_all(self, by: str, item_id: int, approve: bool) -> int:
        """Approve or reject every pending proposal of a mail (MTR-008)."""
        with self._session() as session:
            action_ids = session.mail_action_ids(item_id)
        assistant = self.instance.assistant
        count = 0
        for action_id in action_ids:
            if assistant.action(action_id).state is not State.PROPOSED:
                continue
            if approve:
                assistant.approve(by, action_id)
            else:
                assistant.reject(by, action_id)
            count += 1
        return count

    # ── the mailbox tools (MBX-002 to MBX-007) ──────────────────────────────
    def sorter(self) -> MailSorter:
        """How tuning reads triaged mail (MTR-015)."""
        return MailSorter(self)

    def todo_sorter(self) -> TodoSorter:
        """How tuning reads action mail and its todos (TUN-019, MTR-016)."""
        return TodoSorter(self)

    def module(self) -> Module:
        return Module("mail", DESCRIPTION, tools=tuple(self._tools()), workloads=WORKLOADS)

    def _labels(self, session: SqliteSession) -> list[str]:
        names = [s.name for s in session.list_scopes()]
        return [*names, tr.ACTION_LABEL, tr.DOCUMENT_LABEL, tr.NOISE_LABEL]

    def _allowed(
        self, c: MailConnectionRecord, session: SqliteSession | None = None
    ) -> WriteAllowed:
        """What a writing session of ``c`` may touch (MBX-001): declared names only."""
        if session is None:
            with self._session() as own:
                return self._allowed(c, own)
        labels = self._labels(session)
        swept_boxes = {b.name for b in session.mailboxes_of(c.id)} | {INBOX}
        targets = {INBOX}
        attributes: set[str] = set()
        if c.completed_folder in SPECIAL_USE:
            attributes.add(c.completed_folder)
        else:
            targets.add(c.completed_folder)
        keywords: set[str] = set()
        create: set[str] = set()
        if c.label_mode == tr.LABEL_MAILBOXES:
            boxes = {c.label_prefix + label for label in labels}
            targets |= boxes
            create |= boxes
        elif c.label_mode == tr.KEYWORDS:
            keywords = {tr.keyword(label) for label in labels}
        return WriteAllowed(
            frozenset(swept_boxes),
            frozenset(targets),
            frozenset(attributes),
            frozenset(keywords),
            frozenset(create),
        )

    @contextmanager
    def _writer(self, c: MailConnectionRecord, session: SqliteSession) -> Generator[MailWriter]:
        if self._writers is not None and self._stack is not None:
            found = self._writers.get(c.id)
            if found is None:
                found = self._stack.enter_context(
                    self.source.write(c.settings(), self._allowed(c, session))
                )
                self._writers[c.id] = found
            yield found
            return
        with self.source.write(c.settings(), self._allowed(c, session)) as found:
            yield found

    def _target(self, call: Call) -> tuple[SqliteSession, MailRecord, MailConnectionRecord]:
        session: SqliteSession = call.session
        mail = session.get_mail(int(call.inputs["mail"]))
        if mail is None:
            raise MailError("there is no such mail")
        c = session.get_mail_connection(mail.connection_id)
        if c is None or c.removed_at is not None:
            raise MailError("its mailbox was removed")
        if not self.here(c):
            raise MailError(f"{c.name} is {NOT_HERE}")
        return session, mail, c

    def _primary(
        self, session: SqliteSession, mail: MailRecord, c: MailConnectionRecord
    ) -> Location:
        """Where the message is now: ``INBOX``, else a folder that is not a label mailbox."""
        labels = (
            {c.label_prefix + label for label in self._labels(session)}
            if c.label_mode == tr.LABEL_MAILBOXES
            else set[str]()
        )
        found = [loc for loc in session.locations(mail.item_id) if loc.mailbox not in labels]
        for loc in found:
            if loc.mailbox.upper() == INBOX:
                return loc
        if not found:
            raise MessageNotFound
        return found[0]

    def _find(
        self, writer: MailWriter, session: SqliteSession, mail: MailRecord, loc: Location
    ) -> int:
        """Select the location's mailbox and find the mail's message there (MBX-007)."""
        selected = writer.select(loc.mailbox)
        known = loc.uid if selected.uidvalidity == loc.uidvalidity else None
        uid = writer.locate(known, mail.stable_id)
        if uid != loc.uid or selected.uidvalidity != loc.uidvalidity:
            session.remove_location(mail.connection_id, loc.mailbox, mail.item_id)
            session.add_location(
                mail.connection_id, loc.mailbox, selected.uidvalidity, uid, mail.item_id
            )
        return uid

    @staticmethod
    def _landed(session: SqliteSession, mail: MailRecord, copied: Any) -> None:
        if copied.uid is not None and copied.uidvalidity is not None:
            session.add_location(
                mail.connection_id, copied.mailbox, copied.uidvalidity, copied.uid, mail.item_id
            )

    def _guarded(self, run: Callable[[Call], dict[str, Any]]) -> Callable[[Call], dict[str, Any]]:
        """Mail errors fail the action with the server's words, secrets redacted (MBX-008)."""

        def wrapped(call: Call) -> dict[str, Any]:
            try:
                return run(call)
            except MessageNotFound:
                raise
            except MailError as exc:
                kind = Unreachable if isinstance(exc, Unreachable) else MailError
                raise kind(secrets.redact(str(exc) or type(exc).__name__)) from None

        return wrapped

    def _guarded_inverse(
        self, undo: Callable[[Call, Mapping[str, Any]], None]
    ) -> Callable[[Call, Mapping[str, Any]], None]:
        def wrapped(call: Call, result: Mapping[str, Any]) -> None:
            try:
                undo(call, result)
            except MessageNotFound:
                raise
            except MailError as exc:
                kind = Unreachable if isinstance(exc, Unreachable) else MailError
                raise kind(secrets.redact(str(exc) or type(exc).__name__)) from None

        return wrapped

    def _seen(self, call: Call, add: bool) -> dict[str, Any]:
        session, mail, c = self._target(call)
        loc = self._primary(session, mail, c)
        with self._writer(c, session) as writer:
            uid = self._find(writer, session, mail, loc)
            writer.store(uid, SEEN, add)
        return {"item_id": mail.item_id, "mailbox": loc.mailbox}

    def _mark_read(self, call: Call) -> dict[str, Any]:
        return self._seen(call, True)

    def _mark_unread(self, call: Call, result: Mapping[str, Any]) -> None:
        self._seen(call, False)

    def _label(self, call: Call) -> dict[str, Any]:
        session, mail, c = self._target(call)
        label = str(call.inputs["label"])
        loc = self._primary(session, mail, c)
        with self._writer(c, session) as writer:
            uid = self._find(writer, session, mail, loc)
            if c.label_mode == tr.KEYWORDS:
                word = tr.keyword(label)
                writer.store(uid, word, True)
                return {"item_id": mail.item_id, "mode": tr.KEYWORDS, "keyword": word}
            if c.label_mode != tr.LABEL_MAILBOXES:
                raise MailError("labels are off for this mailbox")
            copied = writer.copy(uid, c.label_prefix + label)
            self._landed(session, mail, copied)
        return {
            "item_id": mail.item_id,
            "mode": tr.LABEL_MAILBOXES,
            "mailbox": copied.mailbox,
            "uidvalidity": copied.uidvalidity,
            "uid": copied.uid,
        }

    def _unlabel(self, call: Call, result: Mapping[str, Any]) -> None:
        session, mail, c = self._target(call)
        with self._writer(c, session) as writer:
            if result.get("mode") == tr.KEYWORDS:
                loc = self._primary(session, mail, c)
                uid = self._find(writer, session, mail, loc)
                writer.store(uid, str(result["keyword"]), False)
                return
            box = str(result["mailbox"])
            home = self._primary(session, mail, c).mailbox
            selected = writer.select(box)
            known = result.get("uid") if selected.uidvalidity == result.get("uidvalidity") else None
            uid = writer.locate(known if isinstance(known, int) else None, mail.stable_id)
            writer.move(uid, home)
            session.remove_location(c.id, box, mail.item_id)

    def _folder(self, writer: MailWriter, c: MailConnectionRecord) -> str:
        found = completed_mailbox(writer.mailboxes(), c.completed_folder)
        if found is None:
            raise MailError(f"the completed folder {c.completed_folder} was not found")
        return found

    def _move(self, call: Call) -> dict[str, Any]:
        session, mail, c = self._target(call)
        loc = self._primary(session, mail, c)
        with self._writer(c, session) as writer:
            target = self._folder(writer, c)
            uid = self._find(writer, session, mail, loc)
            copied = writer.move(uid, target)
        session.remove_location(c.id, loc.mailbox, mail.item_id)
        self._landed(session, mail, copied)
        return {
            "item_id": mail.item_id,
            "from": loc.mailbox,
            "to": target,
            "uidvalidity": copied.uidvalidity,
            "uid": copied.uid,
        }

    def _move_back(self, call: Call, result: Mapping[str, Any]) -> None:
        session, mail, c = self._target(call)
        box, home = str(result["to"]), str(result["from"])
        allowed = self._allowed(c, session)  # and where it went, whatever the setting says now
        allowed = dataclasses.replace(allowed, targets=allowed.targets | {box})
        with self.source.write(c.settings(), allowed) as writer:
            selected = writer.select(box)
            known = result.get("uid") if selected.uidvalidity == result.get("uidvalidity") else None
            uid = writer.locate(known if isinstance(known, int) else None, mail.stable_id)
            copied = writer.move(uid, home)
        session.remove_location(c.id, box, mail.item_id)
        self._landed(session, mail, copied)

    def _create(self, call: Call) -> dict[str, Any]:
        session: SqliteSession = call.session
        c = session.get_mail_connection(int(call.inputs["connection"]))
        if c is None or c.removed_at is not None or not self.here(c):
            raise MailError("this mailbox can't be reached here")
        box = str(call.inputs["mailbox"])
        with self._writer(c, session) as writer:
            writer.create(box)
        return {"mailbox": box}

    @staticmethod
    def _create_rejected(call: Call) -> None:
        """A rejected creation drops the actions waiting for it (MBX-006)."""
        session: SqliteSession = call.session
        session.delete_waiting_for_mailbox(
            int(call.inputs["connection"]), str(call.inputs["mailbox"])
        )

    def _describe(self, call: Call) -> dict[str, str | None]:
        with self._session() as session:
            mail = session.get_mail(int(call.inputs.get("mail", 0) or 0))
            c = session.get_mail_connection(int(call.inputs.get("connection", 0) or 0))
        title = (mail.subject or None) if mail else None
        if call.tool == tr.MARK_READ:
            return {"title": title}
        if call.tool == tr.LABEL:
            return {"title": title, "label": str(call.inputs.get("label"))}
        if call.tool == tr.MOVE:
            noise = call.inputs.get("to") == tr.AS_NOISE
            return {"case": "noise" if noise else "done", "title": title}
        return {"mailbox": str(call.inputs.get("mailbox")), "name": c.name if c else None}

    def _tools(self) -> list[Tool]:
        def schema(extra: dict[str, Any], required: list[str]) -> dict[str, Any]:
            return {
                "type": "object",
                "properties": {**_MAIL, **extra},
                "required": ["mail", *required],
                "additionalProperties": False,
            }

        common: dict[str, Any] = {
            "kind": Kind.ACT,
            "default_level": Level.SUGGEST,
            "describe": self._describe,
            "place": Place.MAIL,
            "sureness": Sureness.LESS_SURE,
        }
        return [
            Tool(
                tr.MARK_READ,
                "Mark a mail as read in its mailbox. Undo marks it unread.",
                schema({}, []),
                run=self._guarded(self._mark_read),
                effect=Effect.EXTERNAL_REVERSIBLE,
                inverse=self._guarded_inverse(self._mark_unread),
                **common,
            ),
            Tool(
                tr.LABEL,
                "Label a mail in its mailbox, as a keyword or a copy in a label mailbox. "
                "Undo removes the label.",
                schema({"label": {"type": "string", "minLength": 1}}, ["label"]),
                run=self._guarded(self._label),
                effect=Effect.EXTERNAL_REVERSIBLE,
                inverse=self._guarded_inverse(self._unlabel),
                **common,
            ),
            Tool(
                tr.MOVE,
                "Move a mail from the inbox to the completed folder. "
                "Undo moves it back to the inbox.",
                schema({"to": {"enum": [tr.COMPLETED, tr.AS_NOISE]}}, ["to"]),
                run=self._guarded(self._move),
                effect=Effect.EXTERNAL_REVERSIBLE,
                inverse=self._guarded_inverse(self._move_back),
                **common,
            ),
            Tool(
                tr.CREATE,
                "Create a label mailbox in a mailbox. It can't be undone, so "
                "each one needs an approval.",
                {
                    "type": "object",
                    "properties": {
                        "connection": {"type": "integer"},
                        "mailbox": {"type": "string", "minLength": 1},
                    },
                    "required": ["connection", "mailbox"],
                    "additionalProperties": False,
                },
                run=self._guarded(self._create),
                effect=Effect.EXTERNAL_IRREVERSIBLE,
                rejected=self._create_rejected,
                kind=Kind.ACT,
                default_level=Level.SUGGEST,
                describe=self._describe,
                place=Place.MAIL,
            ),
        ]


class MailSorter:
    """Triaged mail for the tuning of ``mail.triage`` (MTR-015)."""

    def __init__(self, mail: MailService) -> None:
        self.mail = mail

    def _sorted(self, item_id: int) -> Sorted | None:
        with self.mail._session() as session:  # pyright: ignore[reportPrivateUsage]
            record = session.get_mail(item_id)
            found = session.triage(item_id)
        if record is None or found is None:
            return None
        return Sorted(
            item_id,
            record.subject or "(no subject)",
            found.category,
            found.reason,
            found.answered,
        )

    def sorted(self, item_id: int) -> Sorted | None:
        return self._sorted(item_id)

    def request(self, item_id: int) -> tuple[int, dict[str, Any]] | None:
        with self.mail._session() as session:  # pyright: ignore[reportPrivateUsage]
            record = session.get_mail(item_id)
        if record is None:
            return None
        scopes = self.mail.instance.scopes
        scope_id = scopes.item(item_id).scope_id
        context = scopes.context(scope_id, tr.MAIL_TRIAGE.context_tokens, tr.MAIL_TRIAGE.name).text
        summary = self.mail._summary(record)  # pyright: ignore[reportPrivateUsage]
        return scope_id, {"mail": summary, "scope_context": context}


def _extracts(category: str | None, gist: str | None) -> bool:
    """An action mail, or an info mail whose summary names a date, is read for todos and events
    (MTR-010, MTR-032)."""
    return category == tr.ACTION or (category == tr.FYI and names_date(gist))


def todo_entries(
    output: Mapping[str, Any], options: Mapping[str, str]
) -> list[tuple[str, dict[str, Any]]]:
    """The todos of an answer that are kept: valid titles, at most the area's maximum, in the
    answer's order (MTR-016)."""
    todos = output.get("todos")
    listed: list[Any] = todos if isinstance(todos, list) else []  # pyright: ignore[reportUnknownVariableType]
    try:
        most = min(int(options.get(tr.TODO_MAX, tr.MAX_TODOS)), tr.MAX_TODOS)
    except ValueError:
        most = tr.MAX_TODOS
    kept: list[tuple[str, dict[str, Any]]] = []
    for raw in listed:
        if len(kept) >= most:
            break
        if not isinstance(raw, dict):
            continue
        entry: dict[str, Any] = raw  # pyright: ignore[reportUnknownVariableType]
        try:
            kept.append((check_title(str(entry.get("title") or "")), entry))
        except TodoRejected:
            continue
    return kept


class TodoSorter:
    """Action mail and the todos made from it, for the tuning of ``mail.extract_actions``
    (TUN-019, MTR-016)."""

    def __init__(self, mail: MailService) -> None:
        self.mail = mail

    def _todos(self, item_id: int) -> list[Todo]:
        return [
            t
            for t in self.mail.instance.todos.following(item_id)
            if t.source == tr.MAIL_EXTRACT_ACTIONS.name
        ]

    def sorted(self, item_id: int) -> Sorted | None:
        with self.mail._session() as session:  # pyright: ignore[reportPrivateUsage]
            record = session.get_mail(item_id)
            found = session.triage(item_id)
        if record is None or found is None:
            return None
        todos = sorted(self._todos(item_id), key=lambda t: t.item_id)
        entries = tuple(Entry(t.title, t.state.value, stands(t)) for t in todos)
        return Sorted(
            item_id,
            record.subject or "(no subject)",
            joined([e.title for e in entries if e.stands]),
            found.no_todo,
            entries=entries,
        )

    def request(self, item_id: int) -> tuple[int, dict[str, Any]] | None:
        with self.mail._session() as session:  # pyright: ignore[reportPrivateUsage]
            record = session.get_mail(item_id)
        if record is None:
            return None
        scopes = self.mail.instance.scopes
        scope_id = scopes.item(item_id).scope_id
        workload = tr.MAIL_EXTRACT_ACTIONS
        context = scopes.context(scope_id, workload.context_tokens, workload.name).text
        summary = self.mail._summary(record)  # pyright: ignore[reportPrivateUsage]
        return scope_id, {"mail": summary, "scope_context": context}

    def asks(self, options: Mapping[str, str]) -> bool:
        return options.get(tr.TODO_MODE) != tr.NEVER

    def kept(self, output: Mapping[str, Any], options: Mapping[str, str]) -> list[str]:
        return [title for title, _ in todo_entries(output, options)]
