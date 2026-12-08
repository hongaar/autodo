"""An ``httpx`` transport that reaches one declared host only (constitution P1).

Every request must be HTTPS to the declared host on port 443. A redirect is never followed, and
one that points at another host is refused, so no byte reaches an undeclared host.
"""

from __future__ import annotations

import httpx2 as httpx


class Refused(Exception):
    def __init__(self, host: str, declared: str) -> None:
        self.host = host
        super().__init__(f"refused a request to {host}: only {declared} is declared")


class OneHost(httpx.BaseTransport):
    """Sends only to ``host`` over HTTPS, and never follows a redirect elsewhere."""

    def __init__(self, host: str, inner: httpx.BaseTransport | None = None) -> None:
        self.host = host
        self.inner = inner or httpx.HTTPTransport()

    def _check(self, url: httpx.URL) -> None:
        if url.scheme != "https" or url.host != self.host or url.port not in (None, 443):
            raise Refused(url.host or str(url), self.host)

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        self._check(request.url)
        response = self.inner.handle_request(request)
        if response.is_redirect:
            target = request.url.join(response.headers.get("location", ""))
            if target.host != self.host:
                response.close()
                raise Refused(target.host or str(target), self.host)
        return response  # a redirect is never followed: its status fails the request

    def close(self) -> None:
        self.inner.close()
