"""No server of a test listens where another test's server was a moment ago."""

from __future__ import annotations

import socket

from tests.fixtures.spare_ports import END, FIRST, spare_port


def test_port_zero_gives_a_new_port_each_time() -> None:
    seen: list[int] = []
    for _ in range(20):
        with socket.create_server(("127.0.0.1", 0)) as server:
            seen.append(server.getsockname()[1])
    seen.append(spare_port())
    assert len(set(seen)) == len(seen)
    assert all(FIRST <= port < END for port in seen)
