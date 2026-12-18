"""Ports for tests that run in parallel (`pytest -n auto`).

Binding port 0, closing the socket and passing the number on leaves a gap in which another worker
can take the port. These helpers keep the socket bound for as long as the test needs the port.
"""

from __future__ import annotations

import itertools
import os
import socket
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager

import uvicorn

START_TIMEOUT = 10

# Ports below every common ephemeral range (Linux 32768+, macOS and Windows 49152+), which the
# kernel never hands out for port 0 or an outgoing connection. Each xdist worker has its own block.
SPARE_BASE = 20000
SPARE_BLOCK = 500


def _worker() -> int:
    name = os.environ.get("PYTEST_XDIST_WORKER", "gw0")
    return int(name.removeprefix("gw") or 0)


_spare = itertools.count(SPARE_BASE + _worker() * SPARE_BLOCK)


def released_port() -> int:
    """A port that was free a moment ago, for code that only takes a port number.

    Another worker can bind it before the code under test does, so the caller must notice that
    (an "address already in use" exit, or a listener that isn't its own) and retry on a new one.
    """
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def spare_port() -> int:
    """A free port that no other test takes, for code that binds a port number it is given.

    Unlike :func:`released_port`, the number comes from this worker's own block outside the
    ephemeral range, so nothing else in the run binds it between this call and the code's bind.
    """
    end = SPARE_BASE + (_worker() + 1) * SPARE_BLOCK
    for port in _spare:
        if port >= end:
            break
        with socket.socket() as sock:
            try:
                sock.bind(("127.0.0.1", port))
            except OSError:
                continue
            return port
    raise RuntimeError("this worker ran out of spare ports")


@contextmanager
def closed_port() -> Iterator[int]:
    """A port that refuses connections: bound but not listening, so no other test can take it."""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        yield int(sock.getsockname()[1])


@contextmanager
def serving(server: uvicorn.Server) -> Iterator[int]:
    """Run ``server`` in a thread on a socket bound here, and yield its port.

    Build the server with port 0: it serves on the socket it is given, not on its configured port.
    """
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        deadline = time.monotonic() + START_TIMEOUT
        while not server.started:
            if time.monotonic() > deadline or not thread.is_alive():
                raise RuntimeError("the server did not start")
            time.sleep(0.02)
        try:
            yield int(sock.getsockname()[1])
        finally:
            server.should_exit = True
            thread.join(timeout=10)
