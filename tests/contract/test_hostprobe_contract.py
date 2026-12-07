"""The socket host-service probe against real local servers (CON-013, CON-014)."""

from __future__ import annotations

import http.server
import socket
import threading
from collections.abc import Iterator

import pytest

from autodo.adapters.net.hostprobe import SocketHostProbe
from autodo.core.hostservices import HostService, find_host
from tests.fixtures.hostprobe import FakeHostProbe
from tests.fixtures.imap_server import ImapTestServer, running
from tests.fixtures.mail import Tls, tls


@pytest.fixture
def http_port() -> Iterator[int]:
    class Quiet(http.server.BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"Ollama is running")

        def log_message(self, format: str, *args: object) -> None:
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Quiet)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield server.server_address[1]
    server.shutdown()
    server.server_close()


@pytest.fixture
def cert() -> Tls:
    return tls()


def _closed_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.mark.spec("CON-013.a")
def test_an_imap_greeting_answers(cert: Tls) -> None:
    probe = SocketHostProbe()
    with running(ImapTestServer(context=cert.context)) as server:
        assert probe.answers("127.0.0.1", server.port, "imap", 2.0)
    assert not probe.answers("127.0.0.1", _closed_port(), "imap", 1.0)


@pytest.mark.spec("CON-013.b")
def test_an_http_server_answers(http_port: int) -> None:
    probe = SocketHostProbe()
    assert probe.answers("127.0.0.1", http_port, "http", 2.0)
    assert not probe.answers("127.0.0.1", http_port, "imap", 2.0)
    assert probe.resolve("127.0.0.1") == ["127.0.0.1"]
    assert probe.resolve("name.invalid") == []


@pytest.mark.spec("CON-014.a")
def test_no_login_and_nothing_beyond_this_computer(cert: Tls) -> None:
    real = SocketHostProbe()

    class Recording(FakeHostProbe):
        """Real sockets, with host.docker.internal pointed at a public test address."""

        def answers(self, address: str, port: int, protocol: str, timeout: float) -> bool:  # type: ignore[override]
            self.tried.append((address, port, protocol))
            return real.answers(address, port, protocol, timeout)  # type: ignore[arg-type]

    probe = Recording(names={"host.docker.internal": ["203.0.113.10"]})
    with running(ImapTestServer(context=cert.context)) as server:
        service = HostService("a bridge", server.port, "imap")
        assert find_host(service, None, probe) == "127.0.0.1"
        assert server.names() == []  # it greeted; nothing was sent back, no LOGIN
    assert all(address != "203.0.113.10" for address, _, _ in probe.tried)
