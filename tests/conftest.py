"""Test-wide safety: no test can reach a real secret store, GPG home, cloud storage or network (P2).

Every test gets ``GNUPGHOME`` and ``PASSWORD_STORE_DIR`` pointing at empty temporary folders,
and no Proton Drive CLI settings from the environment. Sockets may only connect to
loopback addresses, so no test can reach a real LLM provider or any other host (LLM-011.b).
"""

from __future__ import annotations

import ipaddress
import os
import socket
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests.fixtures import spare_ports

# No server of a test listens where another test's server was a moment ago.
spare_ports.install()

# Tests read and write local times, so they run in UTC on
# every machine and in every xdist worker, whatever the host's timezone is.
os.environ["TZ"] = "UTC"
if hasattr(time, "tzset"):  # not on Windows (the launcher twin's CI job)
    time.tzset()

# Slow tests (a real browser, real containers) are left out of the fast gate (`tools.gate --fast`).
SLOW_PATHS = (
    "tests/e2e/",
    "tests/integration/test_upgrade_script.py",
)

LOOPBACK_NAMES = frozenset({"localhost", "testserver"})


class NetworkBlocked(ConnectionRefusedError):
    """A test tried to open a connection to a non-loopback address."""


def _loopback(host: object) -> bool:
    if not isinstance(host, str):
        return False
    if host in LOOPBACK_NAMES:
        return True
    try:
        ip = ipaddress.ip_address(host.split("%", 1)[0])
    except ValueError:
        return False
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return ip.is_loopback


def _guard(original: Any) -> Any:
    def guarded(self: socket.socket, address: Any, *args: Any) -> Any:
        if self.family in (socket.AF_INET, socket.AF_INET6) and not _loopback(address[0]):
            raise NetworkBlocked(f"tests may not connect to {address[0]}:{address[1]}")
        return original(self, address, *args)

    return guarded


@pytest.fixture(autouse=True)
def _no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(socket.socket, "connect", _guard(socket.socket.connect))
    monkeypatch.setattr(socket.socket, "connect_ex", _guard(socket.socket.connect_ex))


@pytest.fixture(autouse=True)
def _isolate_secrets(
    tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    isolated = tmp_path_factory.mktemp("secrets-isolation")
    monkeypatch.setenv("GNUPGHOME", str(isolated / "gnupg"))
    monkeypatch.setenv("PASSWORD_STORE_DIR", str(isolated / "password-store"))
    for var in (
        "PROTON_DRIVE_CREDENTIALS_STORE",
        "PROTON_DRIVE_CACHE_DIR",
        "PASSWORD_STORE_GPG_OPTS",
    ):
        monkeypatch.delenv(var, raising=False)
    assert not Path(str(isolated)).is_relative_to(Path.home() / ".gnupg")


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    root = Path(str(config.rootpath))
    for item in items:
        where = Path(str(item.path)).relative_to(root).as_posix()
        if where.startswith(SLOW_PATHS):
            item.add_marker(pytest.mark.slow)


@pytest.fixture(autouse=True)
def _secrets_stay_in_their_test() -> Iterator[None]:
    """The registry of secrets is one per process: without this, a password one test registers is
    masked in the output of every later test."""
    try:
        from autodo.core import redaction
    except ImportError:  # the launcher twin's CI job runs without autodo installed
        yield
        return
    before = set(redaction._secrets)  # pyright: ignore[reportPrivateUsage]
    yield
    redaction.forget_all()
    for value in before:
        redaction.register(value)
