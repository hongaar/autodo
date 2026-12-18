"""An IMAP client behind command guards (MIN-001, MBX-001, CON-009; mail-source design 1).

Built on the standard library's ``imaplib``. Every command goes through :meth:`_Guarded._command`,
which refuses anything outside the allowlist before a byte is sent: no ``SELECT`` (mailboxes are
opened with ``EXAMINE``), no ``STORE``, ``COPY``, ``MOVE``, ``EXPUNGE`` and no fetch item that
would set ``\\Seen``. The client connects only to the host and port it was made for.

TLS is mandatory. With a pinned fingerprint the certificate is matched exactly, whatever names it
holds (a local bridge's certificate names only ``127.0.0.1``); without one the CA and host name
checks apply, and a certificate that fails them is reported with its details, so a user can
decide whether to trust it.

Writing is a separate session with its own guard (MBX-001, mail-triage design 1): ``SELECT`` of
a swept mailbox or a declared target, ``UID STORE`` of ``\\Seen`` or a declared keyword with
``.SILENT``, ``UID COPY`` and ``UID MOVE`` to a declared target, and ``CREATE`` of a declared
name. Never ``EXPUNGE``, ``CLOSE``, ``DELETE``, ``RENAME`` or ``APPEND``.
"""

from __future__ import annotations

import base64
import hashlib
import imaplib
import re
import socket
import ssl
from collections.abc import Callable, Generator, Sequence
from contextlib import contextmanager, suppress
from datetime import UTC, datetime, timedelta, timezone
from email.parser import BytesHeaderParser
from typing import Any

from cryptography import x509

from autodo.core.mail.rules import stable_id
from autodo.ports.mail import (
    CertificateInfo,
    CertificateNotTrusted,
    CommandRefused,
    Copied,
    FetchedMessage,
    LoginFailed,
    Mailbox,
    MailboxStatus,
    MailError,
    MessageMeta,
    MessageNotFound,
    NoStartTls,
    Security,
    Selected,
    ServerSettings,
    Unreachable,
    WriteAllowed,
    WriteRefused,
    iter_chunks,
)

ADAPTER_VERSION = "imap-1"
TIMEOUT = 30.0
CHUNK = 100

ALLOWED = frozenset(
    {"CAPABILITY", "STARTTLS", "LOGIN", "LIST", "STATUS", "EXAMINE", "UID", "NOOP", "LOGOUT"}
)
ALLOWED_UID = frozenset({"SEARCH", "FETCH"})
_FETCH_ITEM = re.compile(
    r"^(UID|FLAGS|INTERNALDATE|RFC822\.SIZE|EMAILID|BODY\.PEEK\[[^\]]*\](<\d+\.\d+>)?)$", re.I
)
_FETCH_TOKEN = re.compile(r"BODY\.PEEK\[[^\]]*\](?:<\d+\.\d+>)?|BODY\[[^\]]*\]|[^\s()]+", re.I)
_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
_LIST = re.compile(
    rb'^\((?P<flags>[^)]*)\)\s+(?P<delim>"(?:[^"\\]|\\.)*"|NIL)\s+(?P<name>.*)$', re.I
)
_NUM = re.compile(rb"(MESSAGES|UIDNEXT|UIDVALIDITY)\s+(\d+)", re.I)
_INTERNALDATE = re.compile(rb'INTERNALDATE\s+"([^"]+)"', re.I)
_SIZE = re.compile(rb"RFC822\.SIZE\s+(\d+)", re.I)
_UID = re.compile(rb"UID\s+(\d+)", re.I)
_FLAGS = re.compile(rb"FLAGS\s+\(([^)]*)\)", re.I)
_EMAILID = re.compile(rb"EMAILID\s+\(([^)\s]+)\)", re.I)
_COPYUID = re.compile(r"COPYUID\s+(\d+)\s+(\S+)\s+([^\]\s]+)", re.I)
WRITE_ALLOWED = frozenset(
    {"CAPABILITY", "STARTTLS", "LOGIN", "LIST", "NOOP", "LOGOUT", "SELECT", "UID", "CREATE"}
)
WRITE_UID = frozenset({"SEARCH", "FETCH", "STORE", "COPY", "MOVE"})
STORE_MODES = frozenset({"+FLAGS.SILENT", "-FLAGS.SILENT"})
SEEN = "\\Seen"

Resolver = Callable[[str], str]
Check = Callable[[str | bytes, Sequence[object]], None]


def _text(value: object) -> str:
    return value.decode("utf-8", "replace") if isinstance(value, bytes) else str(value)


def check_command(name: str | bytes, args: Sequence[object]) -> None:
    """Refuse anything outside the read-only allowlist (MIN-001.a/b)."""
    upper = _text(name).upper()
    if upper not in ALLOWED:
        raise CommandRefused(f"{upper} is not allowed: this connection only reads")
    if upper != "UID":
        return
    sub = _text(args[0]).upper() if args else ""
    if sub not in ALLOWED_UID:
        raise CommandRefused(f"UID {sub} is not allowed: this connection only reads")
    if sub == "FETCH":
        _check_fetch(_text(args[2]) if len(args) > 2 else "")


def _check_fetch(items: str) -> None:
    for item in _FETCH_TOKEN.findall(items):
        if not _FETCH_ITEM.match(item):
            raise CommandRefused(f"UID FETCH of {item} is not allowed: it is not a peek")


class WriteGuard:
    """The writing allowlist of one session (MBX-001.b); targets by attribute resolve on LIST."""

    def __init__(self, allowed: WriteAllowed) -> None:
        self.allowed = allowed
        self.targets: set[str] = set(allowed.targets)

    def resolve(self, boxes: list[Mailbox]) -> None:
        for box in boxes:
            if any(box.has(a) for a in self.allowed.attributes):
                self.targets.add(box.name)

    def check(self, name: str | bytes, args: Sequence[object]) -> None:
        upper = _text(name).upper()
        if upper not in WRITE_ALLOWED:
            raise CommandRefused(f"{upper} is not allowed: mailbox actions never send it")
        if upper == "SELECT":
            box = _unquote(_text(args[0]).encode()) if args else ""
            if box not in self.allowed.select and box not in self.targets:
                raise CommandRefused(f"SELECT of {box} is not allowed: not a declared mailbox")
        elif upper == "CREATE":
            box = _unquote(_text(args[0]).encode()) if args else ""
            if box not in self.allowed.create:
                raise CommandRefused(f"CREATE of {box} is not allowed: it is not a declared name")
        elif upper == "UID":
            self._check_uid(args)

    def _check_uid(self, args: Sequence[object]) -> None:
        sub = _text(args[0]).upper() if args else ""
        if sub not in WRITE_UID:
            raise CommandRefused(f"UID {sub} is not allowed: mailbox actions never send it")
        if sub == "FETCH":
            _check_fetch(_text(args[2]) if len(args) > 2 else "")
        elif sub == "STORE":
            mode = _text(args[2]).upper() if len(args) > 2 else ""
            if mode not in STORE_MODES:
                raise CommandRefused(f"STORE {mode} is not allowed: only (+|-)FLAGS.SILENT")
            flags = _text(args[3]).strip("()").split() if len(args) > 3 else []
            for flag in flags or [""]:
                if flag.lower() != SEEN.lower() and flag not in self.allowed.keywords:
                    raise CommandRefused(f"STORE of {flag} is not allowed: not a declared flag")
        elif sub in ("COPY", "MOVE"):
            box = _unquote(_text(args[2]).encode()) if len(args) > 2 else ""
            if box not in self.targets:
                raise CommandRefused(f"{sub} to {box} is not allowed: it is not a declared target")


def fingerprint(der: bytes) -> str:
    return hashlib.sha256(der).hexdigest()


def certificate_info(der: bytes) -> CertificateInfo:
    cert = x509.load_der_x509_certificate(der)
    return CertificateInfo(
        fingerprint(der),
        cert.subject.rfc4514_string() or "(no subject)",
        cert.not_valid_before_utc.strftime("%Y-%m-%d"),
        cert.not_valid_after_utc.strftime("%Y-%m-%d"),
    )


def utf7_encode(name: str) -> str:
    """IMAP's modified UTF-7 for mailbox names (RFC 3501 5.1.3)."""
    out: list[str] = []
    buffer: list[str] = []

    def flush() -> None:
        if buffer:
            raw = "".join(buffer).encode("utf-16-be")
            out.append("&" + base64.b64encode(raw).decode().rstrip("=").replace("/", ",") + "-")
            buffer.clear()

    for ch in name:
        if 0x20 <= ord(ch) <= 0x7E:
            flush()
            out.append("&-" if ch == "&" else ch)
        else:
            buffer.append(ch)
    flush()
    return "".join(out)


def utf7_decode(name: str) -> str:
    def repl(m: re.Match[str]) -> str:
        body = m[1]
        if not body:
            return "&"
        padded = body.replace(",", "/") + "=" * (-len(body) % 4)
        return base64.b64decode(padded).decode("utf-16-be")

    return re.sub(r"&([^-]*)-", repl, name)


def quote(text: str) -> str:
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _unquote(raw: bytes) -> str:
    text = raw.decode("utf-8", "replace").strip()
    if len(text) >= 2 and text[0] == text[-1] == '"':
        text = text[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    return utf7_decode(text)


def imap_date(day: datetime) -> str:
    return f"{day.day:02d}-{_MONTHS[day.month - 1]}-{day.year:04d}"


def _internal_date(meta: bytes) -> datetime | None:
    found = _INTERNALDATE.search(meta)
    if found is None:
        return None
    text = found[1].decode().strip()
    try:
        day, month, rest = text.split("-", 2)
        year, clock, zone = rest.split(" ")
        hours, minutes, seconds = (int(p) for p in clock.split(":"))
        sign = 1 if zone[0] == "+" else -1
        offset = sign * (int(zone[1:3]) * 60 + int(zone[3:5]))
        naive = datetime(
            int(year), _MONTHS.index(month.title()) + 1, int(day), hours, minutes, seconds
        )
        return naive.replace(tzinfo=timezone(timedelta(minutes=offset))).astimezone(UTC)
    except (ValueError, IndexError):
        return None


def _message_id(header: bytes) -> str | None:
    value = BytesHeaderParser().parsebytes(header).get("Message-ID")
    if value is None:
        return None
    text = " ".join(str(value).split())
    return text or None


class _Guarded(imaplib.IMAP4):
    """``imaplib`` with the allowlist, a fixed destination and our own TLS."""

    def __init__(
        self,
        settings: ServerSettings,
        context: ssl.SSLContext,
        resolve: Resolver,
        timeout: float,
        check: Check = check_command,
    ) -> None:
        self._check = check
        self._declared = (settings.host, settings.port)
        self._settings = settings
        self._context = context
        self._resolve = resolve
        self._implicit = settings.security is Security.TLS
        self.peer_der: bytes | None = None
        super().__init__(settings.host, settings.port, timeout)

    def open(self, host: str = "", port: int = 143, timeout: float | None = None) -> None:
        if (host, port) != self._declared:
            raise CommandRefused(f"{host}:{port} is not this connection's server")
        super().open(host, port, timeout)

    def _create_socket(self, timeout: float | None = None) -> socket.socket:
        address = self._resolve(self.host)
        sock = socket.create_connection((address, self.port), timeout)
        if not self._implicit:
            return sock
        wrapped = self._context.wrap_socket(sock, server_hostname=self.host)
        self.peer_der = wrapped.getpeercert(binary_form=True)
        return wrapped

    def _command(self, name: str, *args: Any) -> Any:
        self._check(name, args)
        return super()._command(name, *args)  # type: ignore[misc]

    def secure(self) -> None:
        if self._implicit:
            return
        if "STARTTLS" not in self.capabilities:
            raise NoStartTls("the server does not offer STARTTLS")
        self.starttls(self._context)
        sock: Any = self.sock
        self.peer_der = sock.getpeercert(binary_form=True)


class ImapConnection:
    """A logged-in session (the ``MailConnection`` port)."""

    def __init__(self, client: _Guarded) -> None:
        self.client = client
        self._examined: str | None = None

    def _ok(self, typ: str, data: Any, what: str) -> Any:
        if typ != "OK":
            raise Unreachable(f"{what} failed")
        return data

    def capabilities(self) -> frozenset[str]:
        return frozenset(str(c).upper() for c in self.client.capabilities)

    def mailboxes(self) -> list[Mailbox]:
        typ, data = self.client.list('""', '"*"')
        rows = self._ok(typ, data, "LIST")
        found: list[Mailbox] = []
        for row in rows:
            if row is None:
                continue
            if isinstance(row, tuple):
                pair: tuple[Any, Any] = row  # pyright: ignore[reportUnknownVariableType]
                head, literal = bytes(pair[0]), bytes(pair[1])
                m = _LIST.match(head.rstrip())
                name = literal.decode("utf-8", "replace")
            else:
                m = _LIST.match(bytes(row).strip())
                name = _unquote(m["name"]) if m else ""
            if m is None:
                continue
            flags = frozenset(f.decode() for f in m["flags"].split())
            found.append(Mailbox(name, flags))
        return found

    def status(self, mailbox: str) -> MailboxStatus:
        typ, data = self.client.status(
            quote(utf7_encode(mailbox)), "(MESSAGES UIDNEXT UIDVALIDITY)"
        )
        rows = self._ok(typ, data, f"STATUS {mailbox}")
        values = {
            k.decode().upper(): int(v)
            for k, v in _NUM.findall(b" ".join(r for r in rows if isinstance(r, bytes)))
        }
        return MailboxStatus(
            values.get("UIDVALIDITY", 0), values.get("UIDNEXT", 0), values.get("MESSAGES", 0)
        )

    def examine(self, mailbox: str) -> MailboxStatus:
        typ, data = self.client.select(quote(utf7_encode(mailbox)), readonly=True)
        self._ok(typ, data, f"EXAMINE {mailbox}")
        self._examined = mailbox
        exists = int(data[0]) if data and data[0] else 0
        _, validity = self.client.response("UIDVALIDITY")
        _, nxt = self.client.response("UIDNEXT")
        return MailboxStatus(_first_int(validity), _first_int(nxt), exists)

    def _search(self, *criteria: str) -> list[int]:
        typ, data = self.client.uid("SEARCH", *criteria)
        rows = self._ok(typ, data, "SEARCH")
        return sorted({int(x) for row in rows if row for x in bytes(row).split()})

    def uids_from(self, first_uid: int) -> list[int]:
        return [u for u in self._search("UID", f"{max(first_uid, 1)}:*") if u >= first_uid]

    def uids_since(self, day: datetime) -> list[int]:
        return self._search("SINCE", imap_date(day))

    def metas(self, uids: Sequence[int]) -> list[MessageMeta]:
        objectid = "OBJECTID" in self.capabilities()
        items = "(UID RFC822.SIZE INTERNALDATE FLAGS" + (" EMAILID" if objectid else "")
        items += " BODY.PEEK[HEADER.FIELDS (MESSAGE-ID)])"
        found: list[MessageMeta] = []
        for chunk in iter_chunks(list(uids), CHUNK):
            typ, data = self.client.uid("FETCH", ",".join(str(u) for u in chunk), items)
            for meta, literal in _records(self._ok(typ, data, "FETCH")):
                uid = _UID.search(meta)
                if uid is None:
                    continue
                size = _SIZE.search(meta)
                flags = _FLAGS.search(meta)
                emailid = _EMAILID.search(meta)
                found.append(
                    MessageMeta(
                        int(uid[1]),
                        int(size[1]) if size else 0,
                        _internal_date(meta),
                        frozenset(f.decode() for f in flags[1].split()) if flags else frozenset(),
                        emailid[1].decode() if emailid else None,
                        _message_id(literal) if literal is not None else None,
                    )
                )
        return found

    def fetch(self, uid: int) -> FetchedMessage | None:
        typ, data = self.client.uid(
            "FETCH", str(uid), "(UID RFC822.SIZE INTERNALDATE FLAGS BODY.PEEK[])"
        )
        for meta, literal in _records(self._ok(typ, data, "FETCH")):
            found = _UID.search(meta)
            if found is None or int(found[1]) != uid or literal is None:
                continue
            size = _SIZE.search(meta)
            flags = _FLAGS.search(meta)
            return FetchedMessage(
                MessageMeta(
                    uid,
                    int(size[1]) if size else len(literal),
                    _internal_date(meta),
                    frozenset(f.decode() for f in flags[1].split()) if flags else frozenset(),
                ),
                literal,
            )
        return None


def _reply(data: Any) -> str:
    for value in data or ():
        if value:
            return _text(value).strip()
    return "no reason given"


def _uid_map(text: str) -> dict[int, int]:
    found = _COPYUID.search(text)
    if found is None:
        return {}

    def expand(part: str) -> list[int]:
        out: list[int] = []
        for piece in part.split(","):
            if ":" in piece:
                a, b = (int(x) for x in piece.split(":", 1))
                out.extend(range(min(a, b), max(a, b) + 1))
            else:
                out.append(int(piece))
        return out

    return dict(zip(expand(found[2]), expand(found[3]), strict=False)) | {-1: int(found[1])}


class ImapWriter(ImapConnection):
    """A writing session (the ``MailWriter`` port), limited by its :class:`WriteGuard`."""

    def __init__(self, client: _Guarded, guard: WriteGuard) -> None:
        super().__init__(client)
        self.guard = guard

    def _refused(self, what: str, data: Any) -> WriteRefused:
        return WriteRefused(f"the server refused {what}: {_reply(data)}")

    def _run(self, what: str, *args: str) -> tuple[str, Any]:
        try:
            return self.client._simple_command(*args)  # pyright: ignore[reportPrivateUsage]
        except imaplib.IMAP4.error as exc:
            raise WriteRefused(f"the server refused {what}: {exc}") from None

    def select(self, mailbox: str) -> Selected:
        try:
            typ, data = self.client.select(quote(utf7_encode(mailbox)))
        except imaplib.IMAP4.error as exc:
            raise WriteRefused(f"the server refused SELECT {mailbox}: {exc}") from None
        if typ != "OK":
            raise self._refused(f"SELECT {mailbox}", data)
        self._examined = mailbox
        _, validity = self.client.response("UIDVALIDITY")
        _, permanent = self.client.response("PERMANENTFLAGS")
        flags = " ".join(_text(p) for p in permanent or () if p).strip("()").split()
        return Selected(_first_int(validity), frozenset(flags))

    def _stable(self, uid: int) -> str | None:
        found = self.metas([uid])
        if not found:
            return None
        meta = found[0]
        sid = stable_id(meta.email_id, meta.message_id, None)
        if sid is not None:
            return sid
        fetched = self.fetch(uid)
        if fetched is None:
            return None
        return stable_id(None, None, hashlib.sha256(fetched.raw).hexdigest())

    def locate(self, uid: int | None, stable: str) -> int:
        if uid is not None and self._stable(uid) == stable:
            return uid
        kind, _, value = stable.partition(":")
        candidates: list[int] = []
        if kind == "emailid" and "OBJECTID" in self.capabilities():
            candidates = self._search("EMAILID", value)
        elif kind == "message-id":
            candidates = self._search("HEADER", "Message-ID", quote(value))
        for candidate in candidates:
            if self._stable(candidate) == stable:
                return candidate
        raise MessageNotFound

    def flags(self, uid: int) -> frozenset[str]:
        found = self.metas([uid])
        return found[0].flags if found else frozenset()

    def store(self, uid: int, flag: str, add: bool) -> None:
        mode = "+FLAGS.SILENT" if add else "-FLAGS.SILENT"
        typ, data = self._run("STORE", "UID", "STORE", str(uid), mode, f"({flag})")
        if typ != "OK":
            raise self._refused(f"STORE {mode} {flag}", data)

    def _transfer(self, verb: str, uid: int, target: str) -> Copied:
        self.client.response("COPYUID")
        typ, data = self._run(verb, "UID", verb, str(uid), quote(utf7_encode(target)))
        if typ != "OK":
            raise self._refused(f"{verb} to {target}", data)
        _, untagged = self.client.response("COPYUID")
        text = " ".join(_text(d) for d in (data or ()) if d)
        text += " " + " ".join(f"COPYUID {_text(u)}" for u in (untagged or ()) if u)
        mapping = _uid_map(text)
        return Copied(target, mapping.get(-1), mapping.get(uid))

    def copy(self, uid: int, target: str) -> Copied:
        return self._transfer("COPY", uid, target)

    def move(self, uid: int, target: str) -> Copied:
        return self._transfer("MOVE", uid, target)

    def create(self, mailbox: str) -> None:
        typ, data = self._run("CREATE", "CREATE", quote(utf7_encode(mailbox)))
        if typ != "OK":
            raise self._refused(f"CREATE {mailbox}", data)


def _first_int(values: Any) -> int:
    for value in values or ():
        if value:
            try:
                return int(value)
            except (TypeError, ValueError):
                continue
    return 0


def _records(data: list[Any]) -> list[tuple[bytes, bytes | None]]:
    """FETCH responses as (attributes, literal), joining what a server sends after a literal."""
    records: list[tuple[bytes, bytes | None]] = []
    index = 0
    while index < len(data):
        row = data[index]
        if isinstance(row, tuple):
            meta = bytes(row[0])  # pyright: ignore[reportUnknownArgumentType]
            literal = bytes(row[1])  # pyright: ignore[reportUnknownArgumentType]
            if index + 1 < len(data) and isinstance(data[index + 1], bytes):
                meta += b" " + data[index + 1]
                index += 1
            records.append((meta, literal))
        elif isinstance(row, bytes) and row.strip() not in (b"", b")"):
            records.append((row, None))
        index += 1
    return records


class ImapSource:
    """The ``MailSource`` port over IMAP."""

    def __init__(
        self, cafile: str | None = None, resolve: Resolver | None = None, timeout: float = TIMEOUT
    ) -> None:
        self.cafile = cafile
        self.resolve: Resolver = resolve or (lambda host: host)
        self.timeout = timeout

    def _context(self, pinned: bool) -> ssl.SSLContext:
        if pinned:
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
        else:
            context = ssl.create_default_context(cafile=self.cafile)
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        return context

    def _open(
        self, settings: ServerSettings, pinned: bool, check: Check = check_command
    ) -> _Guarded:
        try:
            client = _Guarded(settings, self._context(pinned), self.resolve, self.timeout, check)
            client.secure()
            return client
        except MailError:
            raise
        except ssl.SSLCertVerificationError:
            raise
        except (OSError, imaplib.IMAP4.error, EOFError) as exc:
            raise Unreachable(f"could not connect: {_cause(exc, settings)}") from None

    def peek_certificate(self, settings: ServerSettings) -> CertificateInfo:
        client = self._open(settings, pinned=True)
        try:
            if client.peer_der is None:
                raise Unreachable("the server sent no certificate")
            return certificate_info(client.peer_der)
        finally:
            _close(client)

    @contextmanager
    def connect(self, settings: ServerSettings) -> Generator[ImapConnection]:
        with self._logged_in(settings, check_command) as client:
            yield ImapConnection(client)

    @contextmanager
    def write(self, settings: ServerSettings, allowed: WriteAllowed) -> Generator[ImapWriter]:
        guard = WriteGuard(allowed)
        with self._logged_in(settings, guard.check) as client:
            writer = ImapWriter(client, guard)
            guard.resolve(writer.mailboxes())
            yield writer

    @contextmanager
    def _logged_in(self, settings: ServerSettings, check: Check) -> Generator[_Guarded]:
        try:
            client = self._open(settings, settings.pinned is not None, check)
        except ssl.SSLCertVerificationError:
            raise CertificateNotTrusted(self.peek_certificate(settings), first_time=True) from None
        try:
            der = client.peer_der
            if settings.pinned is not None and (der is None or fingerprint(der) != settings.pinned):
                info = certificate_info(der) if der else CertificateInfo("", "", "", "")
                raise CertificateNotTrusted(info, first_time=False)
            try:
                client.login(quote(settings.user), settings.password)
            except imaplib.IMAP4.error:
                raise LoginFailed("login failed") from None
            yield client
        except (imaplib.IMAP4.error, ConnectionError, TimeoutError, ssl.SSLError, EOFError) as exc:
            raise Unreachable(f"the connection was lost: {type(exc).__name__}") from None
        finally:
            _close(client)


def _close(client: _Guarded) -> None:
    try:
        if client.state in ("AUTH", "SELECTED"):
            client.logout()
        else:
            client.shutdown()
    except Exception:
        with suppress(Exception):
            client.shutdown()


def _cause(exc: BaseException, settings: ServerSettings) -> str:
    """Why a connection failed, in words a user can act on (CON-010)."""
    if isinstance(exc, socket.gaierror):
        return f"no host named {settings.host} was found"
    if isinstance(exc, ConnectionRefusedError):
        return f"nothing answers on {settings.host} port {settings.port}"
    if isinstance(exc, TimeoutError):
        return f"{settings.host} did not answer in time"
    return type(exc).__name__
