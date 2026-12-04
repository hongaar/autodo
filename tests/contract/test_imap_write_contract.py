"""The writing session's contract: only declared writes reach the server (MBX-001.b).

The guard refuses before anything is sent, so the server never receives the refused command.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from autodo.adapters.mail.imap import ImapSource, ImapWriter
from autodo.ports.mail import CommandRefused, WriteAllowed
from tests.fixtures.imap_server import ImapTestServer, running
from tests.fixtures.mail import Tls, settings, tls
from tests.fixtures.synthetic.mail import message

ALLOWED = WriteAllowed(
    select=frozenset({"INBOX"}),
    targets=frozenset({"INBOX", "Labels/Household"}),
    attributes=frozenset({"\\Archive"}),
    keywords=frozenset({"Household"}),
    create=frozenset({"Labels/Household"}),
)
REFUSED: list[tuple[str, tuple[str, ...]]] = [
    ("EXPUNGE", ("EXPUNGE",)),
    ("CLOSE", ("CLOSE",)),
    ("DELETE", ("DELETE", '"INBOX"')),
    ("RENAME", ("RENAME", '"INBOX"', '"Old"')),
    ("APPEND", ("APPEND", '"INBOX"', "{3}")),
    ("STORE", ("UID", "STORE", "1", "+FLAGS.SILENT", "(\\Deleted)")),
    ("STORE", ("UID", "STORE", "1", "+FLAGS.SILENT", "(\\Flagged)")),
    ("STORE", ("UID", "STORE", "1", "FLAGS", "(\\Seen)")),
    ("COPY", ("UID", "COPY", "1", '"Trash"')),
    ("MOVE", ("UID", "MOVE", "1", '"Trash"')),
    ("CREATE", ("CREATE", '"Elsewhere"')),
    ("SELECT", ("SELECT", '"Trash"')),
    ("EXAMINE", ("EXAMINE", '"INBOX"')),
]


@pytest.fixture
def cert() -> Tls:
    return tls()


@pytest.fixture
def server(cert: Tls) -> Iterator[ImapTestServer]:
    with running(ImapTestServer(context=cert.context)) as s:
        s.add_folder("Archive", "\\Archive")
        s.add_folder("Trash", "\\Trash")
        s.deliver(message("One"))
        yield s


@pytest.mark.spec("MBX-001.b")
@pytest.mark.parametrize(("name", "command"), REFUSED, ids=[" ".join(c) for _, c in REFUSED])
def test_other_writes_are_refused(
    server: ImapTestServer, cert: Tls, tmp_path: Path, name: str, command: tuple[str, ...]
) -> None:
    source = ImapSource(cafile=cert.cafile(tmp_path))
    with source.write(settings(server), ALLOWED) as writer:
        assert isinstance(writer, ImapWriter)
        writer.select("INBOX")
        before = len(server.commands)
        with pytest.raises(CommandRefused, match=name):
            writer.client._simple_command(*command)  # pyright: ignore[reportPrivateUsage]
        assert len(server.commands) == before
    assert server.folders["INBOX"].messages[0].flags == set()
    assert "Elsewhere" not in server.folders


@pytest.mark.spec("MBX-001.b")
def test_declared_writes_pass(server: ImapTestServer, cert: Tls, tmp_path: Path) -> None:
    source = ImapSource(cafile=cert.cafile(tmp_path))
    with source.write(settings(server), ALLOWED) as writer:
        writer.select("INBOX")
        uid = writer.locate(None, "message-id:<m1@example.com>")
        writer.store(uid, "\\Seen", True)
        writer.store(uid, "Household", True)
        writer.create("Labels/Household")
        copied = writer.copy(uid, "Labels/Household")
        moved = writer.move(uid, "Archive")
    assert copied.uid == 1 and moved.mailbox == "Archive" and moved.uid == 1
    assert server.subjects("Archive") == ["One"] and server.subjects("INBOX") == []
    assert server.folders["Archive"].messages[0].flags == {"\\Seen", "Household"}
