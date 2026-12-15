"""A declared host suffix in the host-checking proxy (CON-002.d). Synthetic only."""

from __future__ import annotations

import socket

import pytest

from autodo.adapters.net.egress import Allowlist, ConnectProxy


@pytest.mark.spec("CON-002.d")
def test_a_declared_suffix() -> None:
    reached: list[str] = []

    def connect(host: str, port: int) -> socket.socket:
        reached.append(host)
        ours, theirs = socket.socketpair()
        theirs.close()
        return ours

    allowlist = Allowlist((".relay.example.com",), "test")
    said: dict[str, bytes] = {}
    with ConnectProxy(allowlist, connect) as proxy:
        host, port = proxy.url.removeprefix("http://").split(":")
        for name in ("derp3.relay.example.com", "relay.example.com.other.example.net"):
            with socket.create_connection((host, int(port))) as sock:
                sock.sendall(f"CONNECT {name}:443 HTTP/1.1\r\n\r\n".encode())
                said[name] = sock.recv(100)
    assert said["derp3.relay.example.com"].startswith(b"HTTP/1.1 200")
    assert said["relay.example.com.other.example.net"].startswith(b"HTTP/1.1 403")
    assert reached == ["derp3.relay.example.com"]
    assert not allowlist.allows("relay.example.com")
