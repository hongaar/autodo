"""A transport that lets through only the reads a bank adapter declares (constitution P3).

It sits inside :class:`~autodo.adapters.net.onehost.OneHost`, so a request must be HTTPS to the one
declared host *and* one of the declared method and path pairs. Anything else is refused before a
byte is sent, so no adapter can ask a bank to move money even by mistake.
"""

from __future__ import annotations

import re

import httpx2 as httpx

from autodo.adapters.net.onehost import OneHost


class NotAllowed(Exception):
    def __init__(self, method: str, path: str) -> None:
        self.method = method
        self.path = path
        super().__init__(f"refused {method} {path}: the bank adapter only reads")


class Allowed(httpx.BaseTransport):
    """Lets through only ``(method, path pattern)`` pairs in ``allowed``, to ``host`` only."""

    def __init__(
        self,
        host: str,
        allowed: tuple[tuple[str, str], ...],
        inner: httpx.BaseTransport | None = None,
    ) -> None:
        self.allowed = tuple((m, re.compile(p)) for m, p in allowed)
        self.inner = OneHost(host, inner)

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if not any(m == request.method and p.fullmatch(path) for m, p in self.allowed):
            raise NotAllowed(request.method, path)
        return self.inner.handle_request(request)

    def close(self) -> None:
        self.inner.close()
