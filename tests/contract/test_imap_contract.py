"""The IMAP client's contract: read-only commands, its own server only, TLS before LOGIN.

MIN-001.a/b/c, CON-009.a/b/c/d (adapter level; the trust flow in the UI is in the web tests).
"""

from __future__ import annotations

import socket
from collections.abc import Iterator
from pathlib import Path

import pytest

from autodo.adapters.mail.imap import (
    ALLOWED,
    ALLOWED_UID,
    ImapConnection,
    ImapSource,
    _Guarded,  # pyright: ignore[reportPrivateUsage]
    check_command,
)
from autodo.ports.mail import (
    CertificateNotTrusted,
    CommandRefused,
    LoginFailed,
    NoStartTls,
    Security,
    Unreachable,
)
from tests.fixtures.imap_server import ImapTestServer, running
from tests.fixtures.mail import Tls, settings, tls
from tests.fixtures.ports import closed_port
from tests.fixtures.synthetic.mail import numbered

READ_ONLY = {
    "CAPABILITY",
    "STARTTLS",
    "LOGIN",
    "LIST",
    "STATUS",
    "EXAMINE",
    "UID SEARCH",
    "UID FETCH",
    "NOOP",
    "LOGOUT",
}


@pytest.fixture
def cert() -> Tls:
    return tls()


@pytest.fixture
def server(cert: Tls) -> Iterator[ImapTestServer]:
    with running(ImapTestServer(context=cert.context)) as s:
        yield s


def _peeked_only(server: ImapTestServer) -> None:
    for command in server.commands:
        assert command.name in READ_ONLY, command
        if command.name == "UID FETCH":
            assert "BODY[" not in command.args.upper().replace("BODY.PEEK[", ""), command


@pytest.mark.spec("MIN-001.a")
def test_reading_sends_only_allowed_commands_and_changes_no_flags(
    server: ImapTestServer, cert: Tls
) -> None:
    for raw in numbered(3):
        server.deliver(raw)
    before = server.flags()
    with ImapSource().connect(settings(server, pinned=cert.fingerprint)) as conn:
        conn.mailboxes()
        conn.status("INBOX")
        conn.examine("INBOX")
        uids = conn.uids_from(1)
        metas = conn.metas(uids)
        bodies = [conn.fetch(u) for u in uids]
    assert len(metas) == 3 and all(b is not None for b in bodies)
    assert {m.message_id for m in metas} == {f"<m{i}@example.com>" for i in (1, 2, 3)}
    _peeked_only(server)
    assert "EXAMINE" in server.names() and "SELECT" not in server.names()
    assert server.flags() == before
    assert all(not flags for flags in before["INBOX"])


@pytest.mark.spec("MIN-001.b")
@pytest.mark.parametrize(
    ("name", "args"),
    [
        ("SELECT", ('"INBOX"',)),
        ("STORE", ("1", "+FLAGS", "(\\Seen)")),
        ("COPY", ("1", '"Archive"')),
        ("MOVE", ("1", '"Archive"')),
        ("CREATE", ('"Labels/X"',)),
        ("DELETE", ('"INBOX"',)),
        ("RENAME", ('"A"', '"B"')),
        ("APPEND", ('"INBOX"',)),
        ("EXPUNGE", ()),
        ("UID", ("STORE", "1", "+FLAGS (\\Seen)")),
        ("UID", ("COPY", "1", '"Archive"')),
        ("UID", ("FETCH", "1", "(BODY[])")),
        ("UID", ("FETCH", "1", "(RFC822)")),
        ("UID", ("FETCH", "1", "(UID BODY[TEXT])")),
    ],
)
def test_other_commands_are_refused_before_sending(
    server: ImapTestServer, cert: Tls, name: str, args: tuple[str, ...]
) -> None:
    with pytest.raises(CommandRefused):
        check_command(name, args)
    with ImapSource().connect(settings(server, pinned=cert.fingerprint)) as conn:
        assert isinstance(conn, ImapConnection)
        conn.examine("INBOX")
        sent = len(server.commands)
        with pytest.raises(CommandRefused):
            conn.client._command(name, *args)  # pyright: ignore[reportPrivateUsage]
        conn.client.noop()
    after = [c.name for c in server.commands[sent:]]
    assert after == ["NOOP", "LOGOUT"], "nothing from the refused command reached the server"


def test_the_allowlist_is_the_read_only_set() -> None:
    assert ALLOWED | {f"UID {s}" for s in ALLOWED_UID} - {"UID"} >= READ_ONLY - {"UID"}
    for name in ("SELECT", "STORE", "COPY", "MOVE", "EXPUNGE", "APPEND", "CREATE"):
        assert name not in ALLOWED


@pytest.mark.spec("MIN-001.c")
def test_only_the_declared_host_and_port(server: ImapTestServer, cert: Tls) -> None:
    other = socket.socket()
    other.bind(("127.0.0.1", 0))
    other.listen(1)
    other.settimeout(0.5)
    other_port = other.getsockname()[1]
    try:
        declared = settings(server, pinned=cert.fingerprint)
        client = _Guarded(declared, ImapSource()._context(True), lambda h: h, 5)  # pyright: ignore[reportPrivateUsage]
        try:
            with pytest.raises(CommandRefused):
                client.open("127.0.0.1", other_port)
            with pytest.raises(CommandRefused):
                client.open("localhost", server.port)
        finally:
            client.shutdown()
        with pytest.raises(TimeoutError):
            other.accept()
    finally:
        other.close()


@pytest.mark.spec("CON-009.a")
def test_a_self_signed_certificate_is_used_once_its_fingerprint_is_trusted(
    server: ImapTestServer, cert: Tls
) -> None:
    with pytest.raises(CertificateNotTrusted) as refused, ImapSource().connect(settings(server)):
        pass
    assert refused.value.first_time
    assert refused.value.certificate.fingerprint == cert.fingerprint
    assert "LOGIN" not in server.names()
    with ImapSource().connect(settings(server, pinned=cert.fingerprint)) as conn:
        assert conn.examine("INBOX").messages == 0
    assert "LOGIN" in server.names()


@pytest.mark.spec("CON-009.b")
def test_a_changed_certificate_is_refused_before_login(server: ImapTestServer) -> None:
    trusted = tls().fingerprint
    pinned = settings(server, pinned=trusted)
    with pytest.raises(CertificateNotTrusted) as refused, ImapSource().connect(pinned):
        pass
    assert not refused.value.first_time
    assert refused.value.state == "certificate changed"
    assert "LOGIN" not in server.names()


@pytest.mark.spec("CON-009.c")
def test_no_plain_text_login() -> None:
    with running(ImapTestServer(context=None)) as plain:
        with pytest.raises(NoStartTls), ImapSource().connect(settings(plain)):
            pass
        assert "LOGIN" not in plain.names()


@pytest.mark.spec("CON-009.d")
def test_a_certificate_that_validates_needs_no_trust_step(tmp_path: Path) -> None:
    cert = tls("imap.example.com")
    with running(ImapTestServer(context=cert.context, implicit_tls=True)) as server:
        source = ImapSource(cafile=cert.cafile(tmp_path), resolve=lambda _h: "127.0.0.1")
        declared = settings(server, host="imap.example.com", security=Security.TLS)
        with source.connect(declared) as conn:
            conn.examine("INBOX")
        assert "LOGIN" in server.names()


def test_wrong_password_and_nothing_listening(server: ImapTestServer, cert: Tls) -> None:
    wrong = "not-the-" + "password"
    bad = settings(server, pinned=cert.fingerprint, password=wrong)
    with pytest.raises(LoginFailed) as failed, ImapSource().connect(bad):
        pass
    assert wrong not in str(failed.value)
    nothing = settings(server, pinned=cert.fingerprint)
    with closed_port() as port:
        nothing = type(nothing)(
            nothing.host, port, nothing.security, nothing.user, nothing.password
        )
        with pytest.raises(Unreachable), ImapSource(timeout=2).connect(nothing):
            pass


def test_header_and_body_fetches_parse_dates_flags_and_emailids(cert: Tls) -> None:
    server = ImapTestServer(
        context=cert.context, capabilities=("IMAP4rev1", "STARTTLS", "OBJECTID")
    )
    with running(server):
        server.deliver(numbered(1)[0], flags=("\\Flagged",), email_id="M42")
        with ImapSource().connect(settings(server, pinned=cert.fingerprint)) as conn:
            status = conn.examine("INBOX")
            (meta,) = conn.metas(conn.uids_from(1))
            body = conn.fetch(meta.uid)
    assert status.uidnext == 2 and status.uidvalidity == 1
    assert meta.email_id == "M42" and meta.flags == {"\\Flagged"}
    assert meta.internal_date is not None and meta.internal_date.year == 2026
    assert (body is not None and body.raw.startswith(b"From:")) or b"Subject" in body.raw  # type: ignore[union-attr]
