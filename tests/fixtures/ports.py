"""Ports for tests that run in parallel (`pytest -n auto`).

Binding port 0, closing the socket and passing the number on leaves a gap in which another worker
can take the port. These helpers keep the socket bound for as long as the test needs the port.
"""

from __future__ import annotations

import socket
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager

import uvicorn

START_TIMEOUT = 10


def released_port() -> int:
    """A port that was free a moment ago, for code that only takes a port number.

    Another worker can bind it before the code under test does, so the caller must notice that
    (an "address already in use" exit, or a listener that isn't its own) and retry on a new one.
    """
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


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
