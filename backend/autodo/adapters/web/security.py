"""Request checks and response headers that apply to every request (WEB-002 to WEB-004)."""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import PlainTextResponse, Response

from autodo.adapters.net.tailnet import CALLERS
from autodo.core.clients import client_allowed

POLICY = (
    "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self'; "
    "form-action 'self'; frame-ancestors {frames}; base-uri 'none'; object-src 'none'"
)
CONTENT_SECURITY_POLICY = POLICY.format(frames="'none'")
SAME_ORIGIN_FRAMES = POLICY.format(frames="'self'")
"""For a paper's own file only, which the opened paper shows in a frame (WEB-003.c)."""
FRAMED_BY_SELF = "x-autodo-framed-by-self"
"""Set by an endpoint whose answer the app itself shows in a frame; never sent to the browser."""
DOWNLOAD_ONLY = "x-autodo-download-only"
"""Set by an endpoint whose answer is a file to save, never a page: it runs nothing and nobody may
frame it (WEB-003.d); never sent to the browser."""
DOWNLOAD_POLICY = "sandbox; default-src 'none'; frame-ancestors 'none'"
SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})

CallNext = Callable[[Request], Awaitable[Response]]


def _same_origin(request: Request) -> bool:
    expected = f"https://{request.headers.get('host', '')}"
    origin = request.headers.get("origin")
    if origin is not None:
        return origin == expected
    referer = request.headers.get("referer")
    return referer is not None and (referer == expected or referer.startswith(expected + "/"))


def _secure_headers(request: Request, response: Response) -> Response:
    headers = response.headers
    framed = FRAMED_BY_SELF in headers
    if framed:
        del headers[FRAMED_BY_SELF]
    download = DOWNLOAD_ONLY in headers
    if download:
        del headers[DOWNLOAD_ONLY]
        framed = False
    headers["Content-Security-Policy"] = (
        DOWNLOAD_POLICY if download else SAME_ORIGIN_FRAMES if framed else CONTENT_SECURITY_POLICY
    )
    headers["X-Frame-Options"] = "SAMEORIGIN" if framed else "DENY"
    headers["Referrer-Policy"] = "same-origin"
    headers["X-Content-Type-Options"] = "nosniff"
    if not request.url.path.startswith("/assets/"):
        headers["Cache-Control"] = "no-store"
    return response


def forbidden(request: Request) -> Response:
    """``403 Forbidden`` with no page content, but with the usual security headers."""
    return _secure_headers(request, PlainTextResponse("Forbidden", status_code=403))  # text-ok


async def security_middleware(request: Request, call_next: CallNext) -> Response:
    client = request.client.host if request.client else None
    if not client_allowed(client):
        return forbidden(request)
    # A tailnet device Tailscale forwarded to the loopback stays out, unless the instance is open on
    # the tailnet (CAL-014, WEB-006).
    port = request.client.port if request.client else None
    server = request.scope.get("server")
    # The port it connected to, when served on a socket (an in-process client names no address).
    to = server[1] if server and client_allowed(server[0]) else None
    if (
        CALLERS.watching
        and not CALLERS.app_open
        and await run_in_threadpool(CALLERS.forwarded, client, port, to)
    ):
        return forbidden(request)
    if request.method not in SAFE_METHODS and not _same_origin(request):
        return forbidden(request)
    return _secure_headers(request, await call_next(request))
