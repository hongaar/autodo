"""An in-process IMAP4rev1 test server that records every command (mail-source design 6).

It implements the read subset the source uses, plus enough of the rest to record what a client
sends. It can offer STARTTLS or implicit TLS with a certificate made in the test, leave STARTTLS
out, refuse logins, renumber mailboxes (a new UIDVALIDITY), drop the connection after N message
bodies, and advertise ``OBJECTID`` with an ``EMAILID`` per message. :func:`bridge_like` sets it up
the way Proton Bridge behaves (docs/integrations.md, spike #25).

For mailbox actions (mail-triage design 6) it also does ``SELECT``, ``UID STORE``, ``UID COPY``
and ``UID MOVE`` with ``COPYUID``, ``CREATE``, and ``UID SEARCH`` by ``HEADER`` or ``EMAILID``.
A message is in a mailbox at most once (as with labels on Bridge and Gmail): copying or moving it
where it already is adds nothing. ``refuse`` makes chosen commands answer ``NO``.
"""

from __future__ import annotations

import re
import socket
import socketserver
import ssl
import threading
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from dataclasses import dataclass, field
from datetime import UTC, datetime

INTERNALDATE = "%d-%b-%Y %H:%M:%S %z"
_TOKEN = re.compile(rb'"(?:[^"\\]|\\.)*"|\(|\)|\[[^\]]*\]|[^\s()\[]+(?:\[[^\]]*\])?')


@dataclass
class Message:
    uid: int
    raw: bytes
    flags: set[str] = field(default_factory=set[str])
    internal_date: datetime = field(default_factory=lambda: datetime(2026, 12, 1, 9, tzinfo=UTC))
    email_id: str = ""

    def header(self, name: str) -> bytes:
        head = self.raw.split(b"\r\n\r\n", 1)[0]
        lines: list[bytes] = []
        keep = False
        for line in head.split(b"\r\n"):
            if line[:1] in (b" ", b"\t"):
                if keep:
                    lines.append(line)
                continue
            keep = line.lower().startswith(name.lower().encode() + b":")
            if keep:
                lines.append(line)
        return b"\r\n".join(lines) + (b"\r\n" if lines else b"") + b"\r\n"


@dataclass
class Folder:
    name: str
    attributes: tuple[str, ...] = ()
    uidvalidity: int = 1
    next_uid: int = 1
    messages: list[Message] = field(default_factory=list[Message])

    @property
    def selectable(self) -> bool:
        return "\\Noselect" not in self.attributes


@dataclass
class Command:
    tag: str
    name: str
    """Upper case; ``UID FETCH`` and ``UID SEARCH`` keep both words."""
    args: str


class ImapTestServer:
    def __init__(
        self,
        *,
        user: str = "alex@example.com",
        password: str = "mail-test-pass-0123",  # noqa: S107 - synthetic
        capabilities: tuple[str, ...] = ("IMAP4rev1", "STARTTLS", "MOVE", "UIDPLUS"),
        context: ssl.SSLContext | None = None,
        implicit_tls: bool = False,
        host: str = "127.0.0.1",
    ) -> None:
        self.user = user
        self.password = password
        self.capabilities = list(capabilities)
        self.context = context
        self.implicit_tls = implicit_tls
        self.host = host
        self.folders: dict[str, Folder] = {}
        self.commands: list[Command] = []
        self.refuse_login = False
        self.refuse: set[str] = set()
        self.permanent_flags: tuple[str, ...] = ("\\Seen", "\\Flagged", "\\Deleted", "\\*")
        self.drop_after: int | None = None
        self.bodies_sent = 0
        self._emailids = 0
        self._lock = threading.Lock()
        self._server: socketserver.ThreadingTCPServer | None = None
        self.add_folder("INBOX")

    # ── content ─────────────────────────────────────────────────────────────
    def add_folder(self, name: str, *attributes: str, uidvalidity: int = 1) -> Folder:
        folder = Folder(name, tuple(attributes), uidvalidity)
        self.folders[name] = folder
        return folder

    def deliver(
        self,
        raw: bytes,
        folder: str = "INBOX",
        *,
        internal_date: datetime | None = None,
        flags: tuple[str, ...] = (),
        email_id: str | None = None,
    ) -> Message:
        with self._lock:
            box = self.folders[folder]
            self._emailids += 1
            msg = Message(
                box.next_uid,
                raw,
                set(flags),
                internal_date or datetime(2026, 12, 1, 9, tzinfo=UTC),
                email_id or f"E{self._emailids}",
            )
            box.messages.append(msg)
            box.next_uid += 1
            return msg

    def renumber(self, *names: str) -> None:
        """A resync: every named mailbox (default all) gets a new UIDVALIDITY and new UIDs."""
        with self._lock:
            for folder in self.folders.values():
                if names and folder.name not in names:
                    continue
                folder.uidvalidity += 1000
                for index, msg in enumerate(folder.messages):
                    msg.uid = 100 + index
                folder.next_uid = 100 + len(folder.messages)

    def flags(self) -> dict[str, list[set[str]]]:
        return {f.name: [set(m.flags) for m in f.messages] for f in self.folders.values()}

    def names(self) -> list[str]:
        return [c.name for c in self.commands]

    def subjects(self, folder: str) -> list[str]:
        """The subjects of the messages in ``folder``, in order."""
        found: list[str] = []
        for msg in self.folders[folder].messages:
            line = msg.header("Subject").decode().strip()
            found.append(line.partition(":")[2].strip())
        return found

    def message(self, folder: str, subject: str) -> Message | None:
        for msg in self.folders[folder].messages:
            if msg.header("Subject").decode().partition(":")[2].strip() == subject:
                return msg
        return None

    def writes(self) -> list[Command]:
        """Every command that may change a mailbox, as received."""
        reads = {"UID FETCH", "UID SEARCH", "EXAMINE", "LIST", "STATUS", "CAPABILITY", "NOOP"}
        reads |= {"LOGIN", "LOGOUT", "STARTTLS"}
        return [c for c in self.commands if c.name not in reads]

    def examined(self) -> set[str]:
        return {
            _unquote(_tokens(c.args.encode())[0])
            for c in self.commands
            if c.name in ("EXAMINE", "SELECT")
        }

    # ── lifecycle ───────────────────────────────────────────────────────────
    @property
    def port(self) -> int:
        assert self._server is not None
        return int(self._server.server_address[1])

    def start(self) -> ImapTestServer:
        owner = self

        class Handler(socketserver.StreamRequestHandler):
            def handle(self) -> None:
                _Session(owner, self.request).run()

        class Server(socketserver.ThreadingTCPServer):
            allow_reuse_address = True
            daemon_threads = True

        self._server = Server((self.host, 0), Handler)
        threading.Thread(target=self._server.serve_forever, daemon=True).start()
        return self

    def stop(self) -> None:
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
            self._server = None


class _Dropped(Exception):
    pass


class _Session:
    def __init__(self, server: ImapTestServer, sock: socket.socket) -> None:
        self.s = server
        self.sock = sock
        self.selected: Folder | None = None
        self.authed = False
        self.tls = False
        if server.implicit_tls:
            assert server.context is not None
            self.sock = server.context.wrap_socket(sock, server_side=True)
            self.tls = True
        self.file = self.sock.makefile("rb")

    def send(self, data: bytes) -> None:
        self.sock.sendall(data)

    def line(self, text: str) -> None:
        self.send(text.encode() + b"\r\n")

    def caps(self) -> str:
        caps = list(self.s.capabilities)
        if self.tls or self.s.context is None:
            caps = [c for c in caps if c != "STARTTLS"]
        return " ".join(caps)

    def run(self) -> None:
        try:
            self.line("* OK test IMAP server ready")
            while True:
                raw = self.file.readline()
                if not raw:
                    return
                raw = self._literals(raw)
                text = raw.decode("utf-8", "replace").rstrip("\r\n")
                tag, _, rest = text.partition(" ")
                name, _, args = rest.partition(" ")
                name = name.upper()
                if name == "UID":
                    sub, _, args = args.partition(" ")
                    name = f"UID {sub.upper()}"
                self.s.commands.append(Command(tag, name, args))
                if self.dispatch(tag, name, args):
                    return
        except (_Dropped, ConnectionError, ssl.SSLError, OSError):
            return
        finally:
            with suppress(OSError):
                self.sock.close()

    def _literals(self, raw: bytes) -> bytes:
        while (m := re.search(rb"\{(\d+)\}\r\n$", raw)) is not None:
            self.send(b"+ go ahead\r\n")
            raw = raw[: m.start()] + b'"' + self.file.read(int(m[1])) + b'"' + self.file.readline()
        return raw

    def dispatch(self, tag: str, name: str, args: str) -> bool:
        s = self.s
        if name == "CAPABILITY":
            self.line(f"* CAPABILITY {self.caps()}")
            self.line(f"{tag} OK CAPABILITY completed")
        elif name == "NOOP":
            self.line(f"{tag} OK NOOP completed")
        elif name == "LOGOUT":
            self.line("* BYE logging out")
            self.line(f"{tag} OK LOGOUT completed")
            return True
        elif name == "STARTTLS":
            if s.context is None or "STARTTLS" not in s.capabilities or self.tls:
                self.line(f"{tag} BAD STARTTLS not available")
                return False
            self.line(f"{tag} OK begin TLS")
            self.sock = s.context.wrap_socket(self.sock, server_side=True)
            self.file = self.sock.makefile("rb")
            self.tls = True
        elif name == "LOGIN":
            parts = _tokens(args.encode())
            user = _unquote(parts[0]) if parts else ""
            password = _unquote(parts[1]) if len(parts) > 1 else ""
            if s.refuse_login or user != s.user or password != s.password:
                self.line(f"{tag} NO [AUTHENTICATIONFAILED] login refused: LOGIN {args}")
            else:
                self.authed = True
                self.line(f"{tag} OK LOGIN completed")
        elif not self.authed:
            self.line(f"{tag} BAD log in first")
        elif name == "LIST":
            for f in s.folders.values():
                attrs = " ".join(f.attributes)
                self.line(f'* LIST ({attrs}) "/" "{f.name}"')
            self.line(f"{tag} OK LIST completed")
        elif name == "STATUS":
            parts = _tokens(args.encode())
            folder = s.folders.get(_unquote(parts[0])) if parts else None
            if folder is None or not folder.selectable:
                self.line(f"{tag} NO no such mailbox")
            else:
                self.line(
                    f'* STATUS "{folder.name}" (MESSAGES {len(folder.messages)} '
                    f"UIDNEXT {folder.next_uid} UIDVALIDITY {folder.uidvalidity})"
                )
                self.line(f"{tag} OK STATUS completed")
        elif name in ("EXAMINE", "SELECT"):
            parts = _tokens(args.encode())
            folder = s.folders.get(_unquote(parts[0])) if parts else None
            if folder is None or not folder.selectable:
                self.line(f"{tag} NO no such mailbox")
                return False
            self.selected = folder
            self.line(f"* {len(folder.messages)} EXISTS")
            self.line(f"* OK [UIDVALIDITY {folder.uidvalidity}] UIDs valid")
            self.line(f"* OK [UIDNEXT {folder.next_uid}] next UID")
            if name == "SELECT":
                flags = " ".join(s.permanent_flags)
                self.line(f"* OK [PERMANENTFLAGS ({flags})] flags")
            else:
                self.line("* OK [PERMANENTFLAGS ()] read-only")
            mode = "READ-ONLY" if name == "EXAMINE" else "READ-WRITE"
            self.line(f"{tag} OK [{mode}] {name} completed")
        elif name == "UID SEARCH":
            self.search(tag, args)
        elif name == "UID FETCH":
            self.fetch(tag, args)
        elif name in s.refuse:
            self.line(f"{tag} NO [CANNOT] {name} refused by the test server")
        elif name == "UID STORE":
            self.store(tag, args)
        elif name in ("UID COPY", "UID MOVE"):
            self.transfer(tag, name.split()[1], args)
        elif name == "CREATE":
            parts = _tokens(args.encode())
            box = _unquote(parts[0]) if parts else ""
            if not box or box in s.folders:
                self.line(f"{tag} NO [ALREADYEXISTS] {box} exists")
            else:
                s.add_folder(box)
                self.line(f"{tag} OK CREATE completed")
        else:
            self.line(f"{tag} NO {name} is not supported by the test server")
        return False

    def search(self, tag: str, args: str) -> None:
        folder = self.selected
        if folder is None:
            self.line(f"{tag} BAD nothing selected")
            return
        words = args.split()
        found: list[int] = []
        if len(words) >= 3 and words[0].upper() == "HEADER":
            parts = _tokens(args.encode())
            field_name, value = _unquote(parts[1]), _unquote(parts[2]).lower()
            found = [
                m.uid
                for m in folder.messages
                if value in m.header(field_name).decode("utf-8", "replace").lower()
            ]
        elif len(words) >= 2 and words[0].upper() == "EMAILID":
            found = [m.uid for m in folder.messages if m.email_id == words[1]]
        elif len(words) >= 2 and words[0].upper() == "UID":
            found = [m.uid for m in folder.messages if m.uid in _set(words[1], folder)]
        elif len(words) >= 2 and words[0].upper() == "SINCE":
            day = datetime.strptime(words[1], "%d-%b-%Y").replace(tzinfo=UTC).date()
            found = [m.uid for m in folder.messages if m.internal_date.date() >= day]
        else:
            found = [m.uid for m in folder.messages]
        self.line("* SEARCH" + "".join(f" {u}" for u in found))
        self.line(f"{tag} OK SEARCH completed")

    def fetch(self, tag: str, args: str) -> None:
        folder = self.selected
        if folder is None:
            self.line(f"{tag} BAD nothing selected")
            return
        uid_set, _, items_text = args.partition(" ")
        items = [i.decode() for i in _tokens(items_text.encode()) if i not in (b"(", b")")]
        wanted = _set(uid_set, folder)
        for seq, msg in enumerate(folder.messages, start=1):
            if msg.uid not in wanted:
                continue
            parts: list[str] = [f"UID {msg.uid}"]
            literal: tuple[str, bytes] | None = None
            for item in items:
                upper = item.upper()
                if upper == "FLAGS":
                    parts.append(f"FLAGS ({' '.join(sorted(msg.flags))})")
                elif upper == "INTERNALDATE":
                    parts.append(f'INTERNALDATE "{msg.internal_date.strftime(INTERNALDATE)}"')
                elif upper == "RFC822.SIZE":
                    parts.append(f"RFC822.SIZE {len(msg.raw)}")
                elif upper == "EMAILID" and "OBJECTID" in self.s.capabilities:
                    parts.append(f"EMAILID ({msg.email_id})")
                elif upper.startswith("BODY.PEEK[") or upper.startswith("BODY["):
                    section = item[item.index("[") + 1 : item.rindex("]")]
                    if section.upper().startswith("HEADER.FIELDS"):
                        names = re.findall(r"[A-Za-z0-9-]+", section[len("HEADER.FIELDS") :])
                        body = b"".join(msg.header(n)[:-2] for n in names) + b"\r\n"
                    else:
                        body = msg.raw
                        if upper.startswith("BODY["):
                            msg.flags.add("\\Seen")
                    literal = (f"BODY[{section}]", body)
            head = f"* {seq} FETCH (" + " ".join(parts)
            if literal is None:
                self.line(head + ")")
                continue
            if literal[0] == "BODY[]":
                if self.s.drop_after is not None and self.s.bodies_sent >= self.s.drop_after:
                    raise _Dropped
                self.s.bodies_sent += 1
            self.send(
                f"{head} {literal[0]} {{{len(literal[1])}}}\r\n".encode() + literal[1] + b")\r\n"
            )
        self.line(f"{tag} OK FETCH completed")

    def _writable(self, tag: str) -> Folder | None:
        if self.selected is None:
            self.line(f"{tag} BAD nothing selected")
            return None
        return self.selected

    def store(self, tag: str, args: str) -> None:
        folder = self._writable(tag)
        if folder is None:
            return
        uid_set, mode, flags_text = args.split(" ", 2)
        wanted = _set(uid_set, folder)
        flags = flags_text.strip("()").split()
        for msg in folder.messages:
            if msg.uid not in wanted:
                continue
            if mode.upper().startswith("+"):
                msg.flags.update(flags)
            else:
                msg.flags.difference_update(flags)
        self.line(f"{tag} OK STORE completed")

    def transfer(self, tag: str, verb: str, args: str) -> None:
        folder = self._writable(tag)
        if folder is None:
            return
        uid_set, _, target_text = args.partition(" ")
        target = self.s.folders.get(_unquote(_tokens(target_text.encode())[0]))
        if target is None or not target.selectable:
            self.line(f"{tag} NO [TRYCREATE] no such mailbox")
            return
        wanted = _set(uid_set, folder)
        moving = [m for m in folder.messages if m.uid in wanted]
        pairs: list[tuple[int, int]] = []
        for msg in moving:
            same = next((m for m in target.messages if m.email_id == msg.email_id), None)
            if same is None:
                same = Message(
                    target.next_uid, msg.raw, set(msg.flags), msg.internal_date, msg.email_id
                )
                target.messages.append(same)
                target.next_uid += 1
            pairs.append((msg.uid, same.uid))
        src = ",".join(str(a) for a, _ in pairs)
        dst = ",".join(str(b) for _, b in pairs)
        code = (
            f"[COPYUID {target.uidvalidity} {src} {dst}]"
            if pairs and "UIDPLUS" in self.s.capabilities
            else ""
        )
        if verb == "COPY":
            self.line(f"{tag} OK {code} COPY completed".replace("  ", " "))
            return
        if code:
            self.line(f"* OK {code} moved")
        for msg in moving:
            seq = folder.messages.index(msg) + 1
            folder.messages.remove(msg)
            self.line(f"* {seq} EXPUNGE")
        self.line(f"{tag} OK MOVE completed")


def _tokens(data: bytes) -> list[bytes]:
    return _TOKEN.findall(data)


def _unquote(token: bytes) -> str:
    text = token.decode("utf-8", "replace")
    if len(text) >= 2 and text[0] == text[-1] == '"':
        return text[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    return text


def _set(text: str, folder: Folder) -> set[int]:
    highest = max((m.uid for m in folder.messages), default=0)
    found: set[int] = set()
    for part in text.split(","):
        if ":" in part:
            a, b = part.split(":", 1)
            lo = highest if a == "*" else int(a)
            hi = highest if b == "*" else int(b)
            found.update(range(min(lo, hi), max(lo, hi) + 1))
        else:
            found.add(highest if part == "*" else int(part))
    return found


def bridge_like(context: ssl.SSLContext) -> ImapTestServer:
    """Proton Bridge's behaviour from spike #25: loopback, STARTTLS, attributes, no OBJECTID."""
    server = ImapTestServer(
        capabilities=("IMAP4rev1", "STARTTLS", "MOVE", "UIDPLUS", "IDLE", "UNSELECT", "ID"),
        context=context,
    )
    server.add_folder("Sent", "\\Sent")
    server.add_folder("Archive", "\\Archive")
    server.add_folder("All Mail", "\\All")
    server.add_folder("Folders", "\\Noselect")
    server.add_folder("Labels", "\\Noselect")
    return server


@contextmanager
def running(server: ImapTestServer) -> Iterator[ImapTestServer]:
    server.start()
    try:
        yield server
    finally:
        server.stop()
