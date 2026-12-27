"""Reading mail from a mail server (spec mail/imap-source, change mail-source design 1).

The port speaks in mailboxes, UIDs and raw messages. No protocol types cross it, so the sweep in
``core/mail`` works with any source that can list, examine and fetch without side effects.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Protocol


class Security(StrEnum):
    STARTTLS = "starttls"
    TLS = "tls"


@dataclass(frozen=True, slots=True)
class ServerSettings:
    """Where and how to reach a mail server; the host and port are its only destination."""

    host: str
    port: int
    security: Security
    user: str
    password: str
    pinned: str | None = None
    """A trusted SHA-256 certificate fingerprint (CON-009), as 64 lowercase hex digits."""


@dataclass(frozen=True, slots=True)
class CertificateInfo:
    fingerprint: str
    subject: str
    not_before: str
    not_after: str


class MailError(Exception):
    """A mail server could not be used. ``state`` is the user-facing state (MIN-009)."""

    state = "not reachable"


class Unreachable(MailError):
    state = "not reachable"


class LoginFailed(MailError):
    state = "login failed"


class NoStartTls(MailError):
    state = "not reachable"


class CertificateNotTrusted(MailError):
    """The certificate doesn't validate and isn't the trusted one (CON-009)."""

    state = "certificate changed"

    def __init__(self, certificate: CertificateInfo, first_time: bool) -> None:
        self.certificate = certificate
        self.first_time = first_time
        what = "is not trusted yet" if first_time else "changed"
        super().__init__(f"the server's certificate {what} ({certificate.fingerprint})")


class CommandRefused(MailError):
    """The client refused to send a command outside its allowlist (MIN-001, MBX-001)."""


class MessageNotFound(MailError):
    """The message a mailbox action is for is no longer where it was (MBX-007)."""

    def __init__(self) -> None:
        super().__init__("message not found")


class WriteRefused(MailError):
    """The server refused a write; the message is its reply (MBX-008)."""


@dataclass(frozen=True, slots=True)
class Mailbox:
    name: str
    attributes: frozenset[str]

    def has(self, attribute: str) -> bool:
        return attribute.lower() in {a.lower() for a in self.attributes}


@dataclass(frozen=True, slots=True)
class MailboxStatus:
    uidvalidity: int
    uidnext: int
    messages: int


@dataclass(frozen=True, slots=True)
class MessageMeta:
    uid: int
    size: int
    internal_date: datetime | None
    flags: frozenset[str] = field(default_factory=frozenset[str])
    email_id: str | None = None
    message_id: str | None = None


@dataclass(frozen=True, slots=True)
class FetchedMessage:
    meta: MessageMeta
    raw: bytes


class MailConnection(Protocol):
    """One logged-in, read-only session with a mail server."""

    def capabilities(self) -> frozenset[str]: ...
    def mailboxes(self) -> list[Mailbox]: ...
    def status(self, mailbox: str) -> MailboxStatus: ...
    def examine(self, mailbox: str) -> MailboxStatus: ...
    def uids_from(self, first_uid: int) -> list[int]: ...
    def uids_since(self, day: datetime) -> list[int]: ...
    def metas(self, uids: Sequence[int]) -> list[MessageMeta]:
        """Size, date, flags, ``EMAILID`` and Message-ID of the examined mailbox's messages."""
        ...

    def fetch(self, uid: int) -> FetchedMessage | None: ...


@dataclass(frozen=True, slots=True)
class WriteAllowed:
    """What one writing session may change (MBX-001): everything else is refused unsent.

    ``attributes`` name targets by their special-use attribute (``\\Archive``, ``\\All``); the
    writer resolves them with ``LIST`` before any write.
    """

    select: frozenset[str]
    targets: frozenset[str]
    attributes: frozenset[str] = frozenset()
    keywords: frozenset[str] = frozenset()
    create: frozenset[str] = frozenset()


@dataclass(frozen=True, slots=True)
class Selected:
    uidvalidity: int
    permanent_flags: frozenset[str]

    @property
    def keywords(self) -> bool:
        """Whether the server keeps new keywords (``\\*`` in ``PERMANENTFLAGS``)."""
        return "\\*" in self.permanent_flags


@dataclass(frozen=True, slots=True)
class Copied:
    """Where a copied or moved message landed; ``uid`` is ``None`` without ``COPYUID``."""

    mailbox: str
    uidvalidity: int | None
    uid: int | None


class MailWriter(Protocol):
    """One logged-in session that may change a mailbox, only as :class:`WriteAllowed` says."""

    def capabilities(self) -> frozenset[str]: ...
    def mailboxes(self) -> list[Mailbox]: ...
    def select(self, mailbox: str) -> Selected: ...
    def locate(self, uid: int | None, stable: str) -> int:
        """The UID of the message with the stable id ``stable`` in the selected mailbox (MBX-007).

        ``uid`` is checked first; otherwise the message is searched for by its stable id.
        Raises :class:`MessageNotFound`.
        """
        ...

    def flags(self, uid: int) -> frozenset[str]: ...
    def store(self, uid: int, flag: str, add: bool) -> None: ...
    def copy(self, uid: int, target: str) -> Copied: ...
    def move(self, uid: int, target: str) -> Copied: ...
    def create(self, mailbox: str) -> None: ...


class MailSource(Protocol):
    def connect(self, settings: ServerSettings) -> AbstractContextManager[MailConnection]:
        """Connect, check the certificate, log in; raise a :class:`MailError` on failure."""
        ...

    def write(
        self, settings: ServerSettings, allowed: WriteAllowed
    ) -> AbstractContextManager[MailWriter]:
        """A writing session limited to ``allowed`` (MBX-001)."""
        ...


def iter_chunks(values: Sequence[int], size: int) -> Iterator[Sequence[int]]:
    for start in range(0, len(values), size):
        yield values[start : start + size]


# ── stored records (mail-source design 2) ───────────────────────────────────
@dataclass(frozen=True, slots=True)
class MailConnectionRecord:
    id: int
    name: str
    host: str
    port: int
    security: Security
    user: str
    password: str
    scope_id: int
    sweep_sent: bool
    pinned: str | None
    pending_cert: CertificateInfo | None
    tied_instance_id: str
    state: str | None
    last_error: str | None
    last_attempt_at: datetime | None
    last_success_at: datetime | None
    last_test_at: datetime | None
    last_test_ok: bool | None
    last_test_message: str
    created_at: datetime
    removed_at: datetime | None
    tidy: bool = False
    label_mode: str = "keywords"
    label_prefix: str = ""
    completed_folder: str = "\\Archive"
    folder_prefix: str = ""
    noise_folder: str = "Noise"
    keywords_ok: bool | None = None
    """Whether the server keeps keywords, as last seen; ``None`` before it was checked."""
    webmail: str = ""
    """Where its mail can be opened on the web: ``proton``, ``gmail`` or ``""`` (CON-022)."""

    @property
    def noise_path(self) -> str:
        return self.folder_prefix + self.noise_folder

    def settings(self) -> ServerSettings:
        return ServerSettings(
            self.host, self.port, self.security, self.user, self.password, self.pinned
        )


@dataclass(frozen=True, slots=True)
class MailboxRecord:
    connection_id: int
    name: str
    uidvalidity: int
    last_uid: int
    start_uid: int
    from_at: datetime
    backfill_days: int | None = None
    backfill_since: datetime | None = None
    backfill_by: str | None = None
    backfill_at: datetime | None = None
    backfill_done: bool = False
    backfill_tidy: bool = False


@dataclass(frozen=True, slots=True)
class Location:
    mailbox: str
    uidvalidity: int
    uid: int


@dataclass(frozen=True, slots=True)
class MailRecord:
    item_id: int
    scope_id: int
    connection_id: int
    stable_id: str
    sha256: str
    message_id: str | None
    adapter_version: str
    batch_id: int
    internal_date: datetime | None
    sender: str
    recipients: str
    cc: str
    subject: str
    sent_at: datetime | None
    size: int
    backfill: bool
    imported_at: datetime
    in_reply_to: str | None = None
    references: str | None = None


@dataclass(frozen=True, slots=True)
class NewMail:
    """What the sweep stores for a message it has not seen (MIN-003)."""

    connection_id: int
    scope_id: int
    stable_id: str
    sha256: str
    message_id: str | None
    adapter_version: str
    batch_id: int
    internal_date: datetime | None
    sender: str
    recipients: str
    cc: str
    subject: str
    sent_at: datetime | None
    size: int
    backfill: bool
    in_reply_to: str | None = None
    references: str | None = None


@dataclass(frozen=True, slots=True)
class Triage:
    """A mail's triage (MTR): placed, categorised, or waiting; and whether it may be tidied."""

    item_id: int
    connection_id: int
    state: str
    """``pending`` (not tried yet), ``waiting`` (tried again next run) or ``done``."""
    placed: bool
    categorise: bool
    tidy: bool
    seen: bool
    category: str | None = None
    confidence_pm: int | None = None
    reason: str | None = None
    review: str | None = None
    call_id: str | None = None
    model: str | None = None
    triaged_at: datetime | None = None
    extract: str | None = None
    """Todos from an action mail (MTR-010): ``None``, ``due``, ``waiting``, ``done`` or
    ``failed`` when no answer was usable (MTR-048)."""
    file: str | None = None
    """Filing its files (MTR-011): the same states as ``extract``, without ``failed``."""
    corrected: bool = False
    """A user moved it back after a move (MTR-013): nothing more is requested for it."""
    completed: bool = False
    """Its follow-up moved it to the completed folder (MTR-012)."""
    answered: str | None = None
    """The category the model answered when a fallback replaced it (TUN-003, MTR-015)."""
    no_todo: str | None = None
    """Why an action mail got no todo (MTR-010, MTR-016)."""
    gist: str | None = None
    """What the mail is about, in one sentence from its triage (MTR-020)."""
    record: bool = False
    """Its own text is a bill, receipt or order confirmation to file as a paper (MTR-041)."""


@dataclass(frozen=True, slots=True)
class WaitingAction:
    """A mailbox action waiting for a mailbox to be created (MBX-006)."""

    id: int
    item_id: int
    connection_id: int
    scope_id: int
    tool: str
    inputs: dict[str, object]
    reason: str
    mailbox: str
    create_action_id: int


@dataclass(frozen=True, slots=True)
class Wait:
    """A sent mail read for whether it waits for an answer (MTR-036 to MTR-039)."""

    item_id: int
    connection_id: int
    state: str
    """``check``, ``waiting``, ``none``, ``answered`` or ``not_needed``."""
    sent_at: datetime
    ask: str | None = None
    reason: str | None = None
    call_id: str | None = None
    answer_item_id: int | None = None
    todo_action_id: int | None = None
    """The ``todo.create`` action of its follow-up (MTR-038), once requested."""
    ended_by: str | None = None
    ended_at: datetime | None = None
