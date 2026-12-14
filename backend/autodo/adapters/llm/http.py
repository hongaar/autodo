"""An HTTP client that talks to one declared host only (CON-002, design D2)."""

from __future__ import annotations

import httpx2 as httpx

from autodo.ports.llm import HostRefused

DEFAULT_PORTS = {"http": 80, "https": 443}


def _port(url: httpx.URL) -> int | None:
    return url.port or DEFAULT_PORTS.get(url.scheme)


class HostGuard(httpx.BaseTransport):
    """Refuses requests and redirects to any host but the declared one, before sending."""

    def __init__(self, base_url: str, inner: httpx.BaseTransport | None = None) -> None:
        declared = httpx.URL(base_url)
        self.host = declared.host
        self.port = _port(declared)
        self.inner = inner or httpx.HTTPTransport()
        self.last_body: bytes | None = None

    def allows(self, url: httpx.URL) -> bool:
        return url.host == self.host and _port(url) == self.port

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        if not self.allows(request.url):
            raise HostRefused(f"refused a request to {request.url.host}, not the declared host")
        self.last_body = request.read()
        response = self.inner.handle_request(request)
        if response.is_redirect:
            location = response.headers.get("location", "")
            target = request.url.join(location)
            response.close()
            if not self.allows(target):
                raise HostRefused(
                    f"refused a redirect to {target.host}, not the declared host", self.last_body
                )
        return response

    def close(self) -> None:
        self.inner.close()


def guarded_client(
    base_url: str, timeout_s: float, inner: httpx.BaseTransport | None = None
) -> tuple[httpx.Client, HostGuard]:
    guard = HostGuard(base_url, inner)
    client = httpx.Client(
        transport=guard, follow_redirects=False, timeout=timeout_s, trust_env=False
    )
    return client, guard
