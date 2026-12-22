"""Ports of a test's own (`pytest -n auto`), standard library only: tests/conftest.py uses them.

A port the kernel picks can be one that another test's server had a moment ago. A browser page or a
client that is still trying the old server then talks to the new one. So in tests every server gets
a port from a block of its worker, and a port comes round again only after the whole block is used.
"""

from __future__ import annotations

import itertools
import os
import socket
from typing import Any

# Below every common ephemeral range (Linux 32768+, macOS and Windows 49152+), which the kernel
# never hands out for port 0 or an outgoing connection.
FIRST = 20000
END = 32700

_bind = socket.socket.bind


def _block() -> range:
    """This xdist worker's part of the ports."""
    size = (END - FIRST) // int(os.environ.get("PYTEST_XDIST_WORKER_COUNT", "1"))
    worker = int(os.environ.get("PYTEST_XDIST_WORKER", "gw0").removeprefix("gw"))
    start = FIRST + worker * size
    return range(start, start + size)


_ports = itertools.cycle(_block())


def bind_spare(sock: socket.socket, address: Any) -> None:
    """Bind ``sock`` to the next free port of this worker, on the host of ``address``."""
    for port in itertools.islice(_ports, len(_block())):
        try:
            return _bind(sock, (address[0], port, *address[2:]))
        except OSError:
            continue
    raise RuntimeError("this worker ran out of spare ports")


def _spare_for_zero(sock: socket.socket, address: Any) -> None:
    inet = sock.family in (socket.AF_INET, socket.AF_INET6)
    if inet and isinstance(address, tuple) and address[1] == 0:  # pyright: ignore[reportUnknownArgumentType]
        return bind_spare(sock, address)
    return _bind(sock, address)


def install() -> None:
    """From here on, binding port 0 in this process gives a spare port."""
    socket.socket.bind = _spare_for_zero  # type: ignore[method-assign]


def spare_port() -> int:
    """A free port that no other test takes, for code that binds a port number it is given."""
    with socket.socket() as sock:
        bind_spare(sock, ("127.0.0.1", 0))
        return int(sock.getsockname()[1])
