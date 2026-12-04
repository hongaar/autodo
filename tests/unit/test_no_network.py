"""Tests cannot reach the internet (LLM-011.b)."""

from __future__ import annotations

import socket

import pytest


@pytest.mark.spec("LLM-011.b")
def test_non_loopback_connections_are_refused() -> None:
    with pytest.raises(
        ConnectionRefusedError, match=r"tests may not connect to 192\.0\.2\.1:443"
    ) as e:
        socket.create_connection(("192.0.2.1", 443), timeout=1)
    assert type(e.value).__name__ == "NetworkBlocked"


@pytest.mark.spec("LLM-011.b")
def test_loopback_connections_still_work() -> None:
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        server.listen()
        with socket.create_connection(server.getsockname(), timeout=1):
            pass
