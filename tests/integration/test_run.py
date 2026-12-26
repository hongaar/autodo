"""`autodo run` and `autodo healthcheck` as real processes (CTR-002, CTR-007.c, CTR-008)."""

from __future__ import annotations

import http.client
import json
import os
import signal
import socket
import ssl
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field, replace
from pathlib import Path

import pytest
import trustme
import uvicorn

from autodo.adapters.setup_token import SetupToken
from autodo.adapters.state import save_settings
from autodo.adapters.tls import certificate_names, ensure_tls, fingerprint, load_cert
from autodo.adapters.web.app import RuntimeWeb, WebContext, create_web_app
from autodo.adapters.web.server import build_server
from autodo.runtime import healthcheck
from tests.fixtures.container import FakeContainer, fake_container
from tests.fixtures.instance import Clock, claim, new_instance
from tests.fixtures.ports import closed_port, serving, spare_port
from tests.fixtures.tailscale import FakeTailscale

START_TIMEOUT = 30
STOP_BUDGET = 10
ENTRY = "from autodo.cli import main; raise SystemExit(main())"


@dataclass
class Running:
    container: FakeContainer
    port: int
    proc: subprocess.Popen[str]
    lines: list[str] = field(default_factory=list[str])

    @property
    def output(self) -> str:
        return "".join(self.lines)

    def context(self) -> ssl.SSLContext:
        return ssl.create_default_context(cafile=str(self.container.state / "tls" / "ca.pem"))

    def request(
        self, method: str, path: str, body: dict[str, str] | None = None
    ) -> http.client.HTTPResponse:
        """``body`` is sent as JSON."""
        conn = http.client.HTTPSConnection(
            "localhost", self.port, timeout=10, context=self.context()
        )
        headers = {"Origin": f"https://localhost:{self.port}"}
        data = None
        if body is not None:
            data = json.dumps(body)
            headers["Content-Type"] = "application/json"
        conn.request(method, path, body=data, headers=headers)
        response = conn.getresponse()
        response.read()
        conn.close()
        return response

    def token(self) -> str:
        found = [
            line.split("setup token: ", 1)[1].strip()
            for line in self.lines
            if "setup token: " in line
        ]
        assert len(found) == 1, self.output
        return found[0]

    def stop(self) -> float:
        began = time.monotonic()
        self.proc.send_signal(signal.SIGTERM)
        self.proc.wait(timeout=STOP_BUDGET + 5)
        return time.monotonic() - began


def _start(container: FakeContainer, bin_dir: Path | None = None) -> Running:
    """Start `autodo run` on a port of this test's own, with ``bin_dir`` first on its path."""
    port = spare_port()
    env = {**os.environ, **container.env()}
    if bin_dir is not None:
        env["PATH"] = f"{bin_dir}{os.pathsep}{env['PATH']}"
    proc = subprocess.Popen(
        [sys.executable, "-c", ENTRY, "run", "--port", str(port)],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    running = Running(container, port, proc)
    ready = threading.Event()

    def pump() -> None:
        assert proc.stdout is not None
        for line in proc.stdout:
            running.lines.append(line)
            if "LAN access is" in line:
                ready.set()
        ready.set()

    reader = threading.Thread(target=pump, daemon=True)
    reader.start()
    assert ready.wait(START_TIMEOUT), running.output
    deadline = time.monotonic() + START_TIMEOUT
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            reader.join(timeout=5)  # the reason it stopped is the last thing it wrote
            raise AssertionError(running.output)
        try:
            with (
                socket.create_connection(("127.0.0.1", port), timeout=1) as sock,
                running.context().wrap_socket(sock, server_hostname="localhost"),
            ):
                return running
        except OSError:
            time.sleep(0.05)
    proc.kill()
    raise AssertionError(f"the instance did not listen:\n{running.output}")


@pytest.fixture
def container(tmp_path: Path) -> FakeContainer:
    return fake_container(tmp_path / "container")


@pytest.fixture
def instance(container: FakeContainer) -> Iterator[Running]:
    running = _start(container)
    yield running
    if running.proc.poll() is None:
        running.proc.kill()
        running.proc.wait()


@pytest.mark.spec("CTR-002.a")
def test_start_up(instance: Running) -> None:
    ca = load_cert(instance.container.state / "tls" / "ca.pem")
    assert f"https://localhost:{instance.port}/" in instance.output
    assert fingerprint(ca) in instance.output
    response = instance.request("GET", "/")
    assert response.status == 303
    assert response.headers["location"] == "/setup"
    assert instance.request("GET", "/api/firstrun/setup").status == 200
    assert instance.request("GET", "/healthz").status == 200  # the scheduler is alive


@pytest.mark.spec("CTR-002.b")
def test_clean_shutdown(instance: Running) -> None:
    elapsed = instance.stop()
    assert instance.proc.returncode == 0, instance.output
    assert elapsed < STOP_BUDGET
    assert "autodo stopped" in instance.output
    with pytest.raises(OSError), socket.create_connection(("127.0.0.1", instance.port), timeout=1):
        pass


@pytest.mark.spec("CTR-008.a")
def test_token_on_first_start(instance: Running) -> None:
    token = instance.token()
    assert len(token.split("-")) == 8
    for path in instance.container.state.rglob("*"):
        if path.is_file():
            data = path.read_bytes()
            assert token.encode() not in data, path
            assert token.replace("-", "").encode() not in data, path


@pytest.mark.spec("CTR-008.f")
def test_existing_vault_means_no_token(container: FakeContainer) -> None:
    claimed = claim(container.state)
    claimed.instance.close()
    running = _start(container)
    try:
        assert "setup token" not in running.output
        assert running.request("GET", "/setup").status == 404
        assert running.request("GET", "/").headers["location"] == "/login?next=/"
    finally:
        running.stop()
    assert not (container.state / "setup.json").exists()


def _on_the_tailnet(container: FakeContainer) -> None:
    """A claimed instance that was open on the tailnet when it stopped."""
    instance = claim(container.state).instance
    save_settings(instance.paths, replace(instance.settings, tailnet=True))
    instance.close()
    kept = container.state / "tailscale" / "tailscaled.state"
    kept.parent.mkdir()
    kept.write_text("{}")


def _until(done: Callable[[], bool], what: str) -> None:
    deadline = time.monotonic() + START_TIMEOUT
    while not done():
        assert time.monotonic() < deadline, what
        time.sleep(0.05)


@pytest.mark.spec("WEB-009.a")
def test_on_the_tailnet_before_anyone_logs_in(container: FakeContainer, tmp_path: Path) -> None:
    _on_the_tailnet(container)
    fake = FakeTailscale(tmp_path)
    running = _start(container, fake.bin)
    serve = ["serve", "--bg", "--https=443", f"https+insecure://127.0.0.1:{running.port}"]
    try:
        _until(lambda: serve in fake.commands("autodo"), "the app is not on the tailnet")
        assert fake.keys() == []
        assert running.request("GET", "/").headers["location"] == "/login?next=/"
    finally:
        running.stop()


@pytest.mark.spec("CTR-002.b")
def test_clean_shutdown_while_tailscale_does_not_answer(
    container: FakeContainer, tmp_path: Path
) -> None:
    _on_the_tailnet(container)
    fake = FakeTailscale(tmp_path)
    waiting = fake.silence()
    running = _start(container, fake.bin)
    try:
        _until(waiting.exists, "Tailscale was not asked")
    finally:
        elapsed = running.stop()
    assert elapsed < STOP_BUDGET
    assert running.proc.returncode == 0, running.output


@pytest.mark.spec("CTR-004.a")
def test_restart_after_host_names_were_set(container: FakeContainer) -> None:
    first = _start(container)
    first.stop()
    ca = (container.state / "tls" / "ca.pem").read_bytes()
    first_cert = load_cert(container.state / "tls" / "server.pem")
    assert certificate_names(first_cert) == {"localhost", "127.0.0.1", "::1"}
    claimed = claim(container.state)
    claimed.instance.set_web("alex", False, "autodo.home.arpa\n192.168.1.20")
    claimed.instance.close()
    again = _start(container)
    try:
        assert (
            "issued a new server certificate for: localhost, autodo.home.arpa, 192.168.1.20"
            in again.output
        )
        assert "new certificate authority" not in again.output
    finally:
        again.stop()
    cert = load_cert(container.state / "tls" / "server.pem")
    assert certificate_names(cert) >= {"autodo.home.arpa", "192.168.1.20", "localhost"}
    assert (container.state / "tls" / "ca.pem").read_bytes() == ca


@pytest.mark.spec("CTR-010.b")
def test_a_name_outside_the_ca_logs_a_new_ca(container: FakeContainer) -> None:
    first = _start(container)
    first.stop()
    ca = (container.state / "tls" / "ca.pem").read_bytes()
    claimed = claim(container.state)
    claimed.instance.set_web("alex", False, "autodo.example.com")
    claimed.instance.close()
    again = _start(container)
    try:
        assert "trust the new one on your devices again" in again.output
        new_ca = load_cert(container.state / "tls" / "ca.pem")
        assert fingerprint(new_ca) in again.output
    finally:
        again.stop()
    assert (container.state / "tls" / "ca.pem").read_bytes() != ca


@pytest.mark.spec("CTR-008.e")
def test_restart_before_claiming(instance: Running, container: FakeContainer) -> None:
    old = instance.token()
    instance.stop()
    again = _start(container)
    try:
        new = again.token()
        assert new != old
        assert again.request("POST", "/api/firstrun/setup/token", {"token": old}).status == 401
        assert again.request("POST", "/api/firstrun/setup/token", {"token": new}).status == 200
    finally:
        again.stop()


# ── CTR-007.c ───────────────────────────────────────────────────────────────
def _server(
    tmp_path: Path, healthy: bool, foreign_ca: bool = False
) -> tuple[FakeContainer, uvicorn.Server]:
    container = fake_container(tmp_path / "c")
    clock = Clock()
    state = container.state
    tls = ensure_tls(state / "tls", [], clock)
    cert, key = tls.files.server_cert, tls.files.server_key
    if foreign_ca:
        other = trustme.CA().issue_cert("127.0.0.1", "localhost")
        cert, key = tmp_path / "foreign.pem", tmp_path / "foreign-key.pem"
        other.cert_chain_pems[0].write_to_path(str(cert))
        other.private_key_pem.write_to_path(str(key))
    context = WebContext(
        new_instance(state, clock),
        runtime=RuntimeWeb(
            tls.files, tls.fingerprint, lambda: healthy, SetupToken(state, clock), lambda _: True
        ),
    )
    return container, build_server(create_web_app(context), "127.0.0.1", 0, cert, key, quiet=True)


def _timed_healthcheck(container: FakeContainer, port: int) -> tuple[int, float]:
    began = time.monotonic()
    code = healthcheck(container.layout(), port)
    return code, time.monotonic() - began


@pytest.mark.spec("CTR-007.c")
@pytest.mark.parametrize(
    ("healthy", "foreign_ca", "expected"),
    [(True, False, 0), (False, False, 1), (True, True, 1)],
    ids=["healthy", "unhealthy", "foreign-ca"],
)
def test_healthcheck_command(
    tmp_path: Path, healthy: bool, foreign_ca: bool, expected: int
) -> None:
    container, server = _server(tmp_path, healthy, foreign_ca)
    with serving(server) as port:
        code, elapsed = _timed_healthcheck(container, port)
    assert code == expected
    assert elapsed < 5


@pytest.mark.spec("CTR-007.c")
def test_healthcheck_on_a_closed_port(tmp_path: Path) -> None:
    container = fake_container(tmp_path / "c")
    ensure_tls(container.state / "tls", [], Clock())
    with closed_port() as port:
        code, elapsed = _timed_healthcheck(container, port)
    assert code == 1
    assert elapsed < 5


@pytest.mark.spec("CTR-007.c")
def test_healthcheck_cli_against_a_running_instance(instance: Running) -> None:
    result = subprocess.run(
        [sys.executable, "-c", ENTRY, "healthcheck", "--port", str(instance.port)],
        env={**os.environ, **instance.container.env()},
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "healthy" in result.stdout


# ── WEB-001 ─────────────────────────────────────────────────────────────────
@pytest.mark.spec("WEB-001.a")
def test_unusable_tls_files_stop_the_start(container: FakeContainer) -> None:
    (container.state / "tls").write_text("not a folder")
    with closed_port() as port:
        result = subprocess.run(
            [sys.executable, "-c", ENTRY, "run", "--port", str(port)],
            env={**os.environ, **container.env()},
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        assert result.returncode != 0
        assert "cannot set up TLS" in result.stderr
        assert str(container.state / "tls") in result.stderr
        with pytest.raises(OSError), socket.create_connection(("127.0.0.1", port), timeout=1):
            pass


@pytest.mark.spec("WEB-001.b")
def test_only_tls_is_spoken(instance: Running) -> None:
    assert instance.request("GET", "/api/firstrun/setup").status == 200  # HTTPS works
    with socket.create_connection(("127.0.0.1", instance.port), timeout=5) as sock:
        sock.sendall(b"GET /setup HTTP/1.1\r\nHost: localhost\r\n\r\n")
        received = b""
        try:
            while chunk := sock.recv(4096):
                received += chunk
        except OSError:
            pass
    assert b"autodo" not in received
    assert b"Set up" not in received
