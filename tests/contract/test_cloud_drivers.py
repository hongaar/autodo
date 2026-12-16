"""The cloud storage drivers' sign-in, egress and credential rules (STO-006, STO-013 to STO-015).

Google runs against an in-memory Drive API, Proton against a fake of the official CLI; nothing
reaches a network (P2).
"""

from __future__ import annotations

import json
import random
import socket
import threading
from pathlib import Path
from typing import cast

import pytest

from autodo.adapters.net.egress import Allowlist, AllowlistHttp, ConnectProxy, HostRefused
from autodo.adapters.storage import google_drive
from autodo.adapters.storage.proton_drive import ProtonDriveFolder
from autodo.ports.cloud import SignInFailed
from autodo.ports.storage import InvalidName, StorageError
from tests.fixtures.cloud import (
    VAULT,
    FakeProton,
    finish,
    google_driver,
    google_folder,
    proton_folder,
)
from tests.fixtures.fake_drive import FakeGoogle


# ── Google Drive ────────────────────────────────────────────────────────────
@pytest.mark.spec("STO-006.a", "STO-015.a")
def test_google_device_sign_in_asks_for_drive_file_only() -> None:
    google = FakeGoogle()
    driver = google_driver(google)
    sign_in = driver.start_sign_in()
    assert sign_in.prompt.url == "https://www.google.com/device"
    assert sign_in.prompt.code == "ABCD-EFGH"
    assert sign_in.poll() is None  # still waiting for the user
    signed = finish(sign_in)
    assert signed.account == "alex@example.com"
    assert google.device_requests[0]["scope"] == [google_drive.SCOPE]
    backend = driver.open(signed.credentials, VAULT, lambda _: None)
    assert google.folder(VAULT) is not None
    assert backend.folder_path() == f"autodo-{VAULT}"


@pytest.mark.spec("STO-015.a")
def test_google_refuses_a_token_with_other_scopes() -> None:
    google = FakeGoogle()
    google.granted_scope = f"{google_drive.SCOPE} https://www.googleapis.com/auth/drive"
    with pytest.raises(SignInFailed, match="other permissions"):
        finish(google_driver(google).start_sign_in())


@pytest.mark.spec("STO-006.d")
def test_google_declined_sign_in_fails_plainly() -> None:
    google = FakeGoogle()
    google.deny = True
    with pytest.raises(SignInFailed, match="declined"):
        finish(google_driver(google).start_sign_in())


@pytest.mark.spec("STO-013.a")
def test_google_transport_refuses_undeclared_hosts(caplog: pytest.LogCaptureFixture) -> None:
    class Never:
        def request(self, *args: object, **kwargs: object) -> object:
            raise AssertionError("a connection was attempted")

    http = AllowlistHttp(Allowlist(google_drive.HOSTS, google_drive.DRIVER), Never())
    for url in ("https://example.com/x", "http://www.googleapis.com/drive/v3/files"):
        with pytest.raises(HostRefused):
            http.request(url)
    assert "example.com" in caplog.text
    assert google_drive.HOSTS == ("oauth2.googleapis.com", "www.googleapis.com")


@pytest.mark.spec("STO-013.c")
@pytest.mark.parametrize("name", ["../x", "/abs", "a//b", "UPPER", ""])
def test_google_folder_refuses_names_outside_it(name: str) -> None:
    google = FakeGoogle()
    backend = google_folder(google)
    before = len(google.requests)
    for call in (backend.get, backend.delete, backend.stat):
        with pytest.raises(InvalidName):
            call(name)
    with pytest.raises(InvalidName):
        backend.put(name, b"x")
    assert len(google.requests) == before


def test_google_uploads_round_trip_byte_for_byte() -> None:
    """The fake Drive once dropped a trailing ``\\r`` from binary uploads (1 in 256), which made
    the sync tests flaky. Every upload must come back byte for byte."""
    google = FakeGoogle()
    backend = google_folder(google)
    rng = random.Random(7)  # noqa: S311 - reproducible test data, not crypto
    for i in range(64):
        tail = rng.choice([b"\r", b"\n", b"\r\n", b"\n\r"])
        data = rng.randbytes(rng.randrange(1, 600)) + tail
        backend.put(f"objects/o{i}", data)
        assert backend.get(f"objects/o{i}") == data
        backend.put(f"objects/o{i}", data[::-1])
        assert backend.get(f"objects/o{i}") == data[::-1]


# ── Proton Drive ────────────────────────────────────────────────────────────
@pytest.mark.spec("STO-006.b")
def test_proton_sign_in_shows_the_cli_url(tmp_path: Path) -> None:
    proton = FakeProton(tmp_path)
    (proton.state / "approve").unlink()
    sign_in = proton.driver().start_sign_in()
    assert sign_in.prompt.url == "https://account.proton.me/login?synthetic=1"
    assert sign_in.poll() is None
    (proton.state / "approve").touch()
    signed = finish(sign_in)
    assert "auth-session.json" in json.loads(signed.credentials)
    proton.driver().open(signed.credentials, VAULT, lambda _: None)
    assert proton.folder().is_dir()


@pytest.mark.spec("STO-006.d")
def test_proton_refused_sign_in_stores_nothing(tmp_path: Path) -> None:
    proton = FakeProton(tmp_path)
    (proton.state / "approve").unlink()
    (proton.state / "deny").touch()
    with pytest.raises(SignInFailed):
        finish(proton.driver().start_sign_in())
    assert list((tmp_path / "shm").iterdir()) == []


@pytest.mark.spec("STO-014.a")
def test_proton_session_lives_only_in_memory_folders(tmp_path: Path) -> None:
    proton = FakeProton(tmp_path)
    saved: list[bytes] = []
    driver = proton.driver()
    signed = finish(driver.start_sign_in())
    backend = driver.open(signed.credentials, VAULT, saved.append)
    backend.put("a/one", b"1")
    with pytest.raises(StorageError):  # a failing call must remove its folder too
        proton_get_failing(backend)
    backend.list()
    newest = json.loads(saved[-1])["auth-session.json"]
    assert newest == (proton.state / "last_session.json").read_text()
    assert list((tmp_path / "shm").iterdir()) == []
    for call in proton.calls():
        assert str(call["cache"]).startswith(str(tmp_path / "shm"))


def proton_get_failing(backend: object) -> None:
    from autodo.adapters.storage.proton_drive import ProtonDriveFolder

    assert isinstance(backend, ProtonDriveFolder)
    backend._names()["a/ghost"] = 1  # pyright: ignore[reportPrivateUsage] - listed, not stored
    backend.get("a/ghost")


@pytest.mark.spec("STO-014.b", "VLT-004.a")
def test_nothing_secret_on_the_cli_command_line(tmp_path: Path) -> None:
    proton = FakeProton(tmp_path)
    backend = proton_folder(proton)
    backend.put("a/one", b"1")
    session = (proton.state / "last_session.json").read_text()
    for call in proton.calls():
        env = call["env"]
        assert isinstance(env, dict)
        visible = json.dumps(call["argv"]) + json.dumps(env)
        assert session not in visible and '"uid"' not in visible
        assert env["PROTON_DRIVE_CREDENTIALS_STORE"] == "unsafe_file"
        assert env["HTTPS_PROXY"].startswith("http://127.0.0.1:")


@pytest.mark.spec("STO-013.b")
def test_proton_cli_reaches_only_declared_hosts(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    upstream = socket.create_server(("127.0.0.1", 0))
    reached: list[tuple[str, int]] = []

    def connect(host: str, port: int) -> socket.socket:
        reached.append((host, port))
        return socket.create_connection(upstream.getsockname()[:2])

    def accept() -> None:
        conn, _ = upstream.accept()
        conn.close()

    threading.Thread(target=accept, daemon=True).start()
    proton = FakeProton(tmp_path)
    (proton.state / "connect").write_text("drive-api.proton.me example.com")
    driver = proton.driver()
    driver.cli.proxy_connect = connect
    signed = finish(driver.start_sign_in())
    driver.open(signed.credentials, VAULT, lambda _: None)
    results = json.loads((proton.state / "connected.json").read_text())
    assert results["drive-api.proton.me"].endswith("200 Connection established")
    assert results["example.com"].endswith("403 Forbidden")
    assert ("example.com", 443) not in reached
    assert "undeclared host example.com" in caplog.text
    upstream.close()


@pytest.mark.spec("STO-013.d")
def test_proton_block_storage_hosts_are_declared(caplog: pytest.LogCaptureFixture) -> None:
    from autodo.adapters.storage.proton_drive import ProtonCli

    upstream = socket.create_server(("127.0.0.1", 0))
    reached: list[str] = []

    def connect(host: str, port: int) -> socket.socket:
        reached.append(host)
        return socket.create_connection(upstream.getsockname()[:2])

    def accept() -> None:
        while True:
            try:
                upstream.accept()[0].close()
            except OSError:
                return

    threading.Thread(target=accept, daemon=True).start()
    allowed = ("drive-api.proton.me", "fra-storage.proton.me", "zrh-storage.proton.me")
    refused = ("ams-storage.proton.me", "fra-storage.proton.me.example.com", "account.proton.me")
    with ConnectProxy(ProtonCli().allowlist, connect) as proxy:
        host, port = proxy.url.removeprefix("http://").split(":")
        answers: dict[str, bytes] = {}
        for name in (*allowed, *refused):
            with socket.create_connection((host, int(port))) as sock:
                sock.sendall(f"CONNECT {name}:443 HTTP/1.1\r\n\r\n".encode())
                answers[name] = sock.recv(100)
    upstream.close()
    for name in allowed:
        assert answers[name].startswith(b"HTTP/1.1 200"), name
    for name in refused:
        assert answers[name].startswith(b"HTTP/1.1 403"), name
        assert f"undeclared host {name}:443" in caplog.text
    assert reached == list(allowed)


STACK = (
    "file:///snapshot/cli/dist/index.js:1\n"
    "    at downloadBlock (fileDownloader.ts:120:11)\n"
    "    at async Promise.all (index 0)\n"
    "Error: 1 item(s) failed to download\n\n"
)


@pytest.mark.spec("STO-013.e")
def test_proton_refused_host_is_named_without_stack_trace(tmp_path: Path) -> None:
    proton = FakeProton(tmp_path)
    backend = proton_folder(proton)
    (proton.state / "connect").write_text("blocks.example.com")
    (proton.state / "crash").write_text(STACK)
    with pytest.raises(StorageError) as refused:
        backend.list()
    message = str(refused.value)
    assert "Proton Drive needs a storage server autodo doesn't allow yet" in message
    assert "(blocks.example.com)" in message
    assert "downloadBlock" not in message

    (proton.state / "connect").unlink()
    with pytest.raises(StorageError) as failed:
        backend.list()
    assert str(failed.value) == "the Proton Drive CLI failed: Error: 1 item(s) failed to download"


@pytest.mark.spec("STO-013.b")
def test_proxy_refuses_other_ports_and_plain_requests() -> None:
    with ConnectProxy(Allowlist(("drive-api.proton.me",), "test")) as proxy:
        host, port = proxy.url.removeprefix("http://").split(":")
        for request in (
            b"CONNECT drive-api.proton.me:80 HTTP/1.1\r\n\r\n",
            b"GET http://drive-api.proton.me/ HTTP/1.1\r\n\r\n",
        ):
            with socket.create_connection((host, int(port))) as sock:
                sock.sendall(request)
                assert not sock.recv(100).startswith(b"HTTP/1.1 200")


@pytest.mark.spec("STO-013.c")
def test_proton_folder_refuses_names_outside_it(tmp_path: Path) -> None:
    proton = FakeProton(tmp_path)
    backend = proton_folder(proton)
    before = len(proton.calls())
    for name in ("../x", "/abs", "a//b", "UPPER"):
        with pytest.raises(InvalidName):
            backend.put(name, b"x")
        with pytest.raises(InvalidName):
            backend.get(name)
    assert len(proton.calls()) == before


# ── listing vault folders (SHR-001, SHR-011) ────────────────────────────────
OTHER_VAULT = "w" * 32


@pytest.mark.spec("SHR-001.e")
def test_google_lists_the_vault_folders_it_created_and_creates_none() -> None:
    google = FakeGoogle()
    driver = google_driver(google)
    signed = finish(driver.start_sign_in())
    assert driver.vaults(signed.credentials, lambda _: None) == []
    assert google.folder(VAULT) is None
    driver.open(signed.credentials, VAULT, lambda _: None)
    driver.open(signed.credentials, OTHER_VAULT, lambda _: None)
    assert driver.vaults(signed.credentials, lambda _: None) == [VAULT, OTHER_VAULT]


@pytest.mark.spec("SHR-001.e")
def test_proton_lists_the_vault_folders_and_creates_none(tmp_path: Path) -> None:
    proton = FakeProton(tmp_path)
    driver = proton.driver()
    signed = finish(driver.start_sign_in())
    assert driver.vaults(signed.credentials, lambda _: None) == []
    assert not proton.folder().exists()
    driver.open(signed.credentials, VAULT, lambda _: None)
    driver.open(signed.credentials, OTHER_VAULT, lambda _: None)
    assert driver.vaults(signed.credentials, lambda _: None) == [VAULT, OTHER_VAULT]


@pytest.mark.spec("STO-016.b")
def test_proton_inbox_takes_any_name_and_only_moves(tmp_path: Path) -> None:
    proton = FakeProton(tmp_path)
    backend = proton_folder(proton)
    inbox = proton.state / "drive" / "my-files" / "autodo papers" / "Inbox"
    assert not inbox.exists()  # made while the papers are kept here, not on connect
    assert backend.inbox_list() == []
    assert inbox.is_dir()
    (inbox / "bank").mkdir()
    (inbox / "Scan 12 March.PDF").write_bytes(b"%PDF-1.4 synthetic scan")
    (inbox / "bank" / "Statement Q1.xml").write_bytes(b"<synthetic statement/>")
    before = len(proton.calls())
    listed = backend.inbox_list()
    assert [(e.path, e.size) for e in listed] == [
        ("Scan 12 March.PDF", 23),
        ("bank/Statement Q1.xml", 22),
    ]
    assert backend.inbox_get("Scan 12 March.PDF") == b"%PDF-1.4 synthetic scan"
    assert backend.inbox_get("bank/Statement Q1.xml") == b"<synthetic statement/>"
    backend.inbox_move("bank/Statement Q1.xml", "archive/bank/Statement Q1.xml")
    assert (
        inbox / "archive" / "bank" / "Statement Q1.xml"
    ).read_bytes() == b"<synthetic statement/>"
    assert not (inbox / "bank" / "Statement Q1.xml").exists()
    commands = [" ".join(cast(list[str], call["argv"])[:2]) for call in proton.calls()[before:]]
    assert commands.count("filesystem move") == 1
    assert not {"filesystem upload", "filesystem trash", "filesystem delete"} & set(commands)
    touched = [
        arg
        for call in proton.calls()[before:]
        if cast(list[str], call["argv"])[1] in {"download", "move"}
        for arg in cast(list[str], call["argv"])[2:3]
    ]
    assert len(touched) == 3
    assert all(a.startswith("/my-files/autodo papers/Inbox/") for a in touched)
    assert backend.inbox_location() == "/autodo papers/Inbox in Proton Drive"


def _failing(backend: ProtonDriveFolder, command: str) -> list[list[str]]:
    """Make the backend's CLI calls of ``filesystem <command>`` fail; the calls it ran."""
    ran: list[list[str]] = []
    run = backend._run  # pyright: ignore[reportPrivateUsage]

    def failing(args: list[str], files: dict[str, bytes] | None = None) -> str:
        ran.append(args)
        if args[:2] == ["filesystem", command]:
            raise StorageError("the Proton Drive CLI failed: synthetic")
        return run(args, files)

    backend._run = failing  # type: ignore[method-assign]
    return ran


@pytest.mark.spec("STO-022.a")
def test_proton_moves_then_renames_when_the_new_name_is_taken_where_it_was(
    tmp_path: Path,
) -> None:
    proton = FakeProton(tmp_path)
    backend = proton_folder(proton)
    files = proton.state / "drive" / "my-files"
    (files / "autodo papers" / "Inbox").mkdir(parents=True)
    (files / "autodo papers" / "Inbox" / "scan.pdf").write_bytes(b"%PDF-1.4 synthetic scan")
    (files / "Papers").mkdir()  # the new name is taken at the top, not in Documents
    before = len(proton.calls())
    backend.papers_move("Documents/Papers")
    calls = [cast(list[str], c["argv"]) for c in proton.calls()[before:]]
    assert [c for c in calls if c[1] in {"move", "rename"}] == [
        ["filesystem", "move", "/my-files/autodo papers", "/my-files/Documents"],
        ["filesystem", "rename", "/my-files/Documents/autodo papers", "Papers"],
    ]
    moved = files / "Documents" / "Papers" / "Inbox" / "scan.pdf"
    assert moved.read_bytes() == b"%PDF-1.4 synthetic scan"
    assert not (files / "autodo papers").exists()
    assert (files / "Papers").is_dir()


@pytest.mark.spec("STO-022.a")
def test_proton_puts_a_half_done_move_back(tmp_path: Path) -> None:
    proton = FakeProton(tmp_path)
    backend = proton_folder(proton)
    files = proton.state / "drive" / "my-files"
    (files / "autodo papers").mkdir()
    ran = _failing(backend, "move")
    with pytest.raises(StorageError):
        backend.papers_move("Documents/Papers")
    assert ["filesystem", "rename", "/my-files/Papers", "autodo papers"] in ran
    assert (files / "autodo papers").is_dir()
    assert not (files / "Papers").exists()


@pytest.mark.spec("STO-022.a")
def test_proton_papers_move_fails_when_it_cant_tell_where_the_folder_is(tmp_path: Path) -> None:
    proton = FakeProton(tmp_path)
    backend = proton_folder(proton)
    (proton.state / "drive" / "my-files" / "autodo papers").mkdir()
    _failing(backend, "list")
    with pytest.raises(StorageError):  # never "nothing to move" (STO-022)
        backend.papers_move("Documents/Papers")
    assert (proton.state / "drive" / "my-files" / "autodo papers").is_dir()
