"""Request checks and response headers that apply to every request (WEB-002 to WEB-004)."""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from starlette.requests import Request
from starlette.responses import PlainTextResponse, Response

from autodo.core.clients import client_allowed

CONTENT_SECURITY_POLICY = (
    "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self'; "
    "form-action 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'"
)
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
    headers["Content-Security-Policy"] = CONTENT_SECURITY_POLICY
    headers["X-Frame-Options"] = "DENY"
    headers["Referrer-Policy"] = "same-origin"
    headers["X-Content-Type-Options"] = "nosniff"
    if not request.url.path.startswith(("/static/", "/next/assets/")):
        headers["Cache-Control"] = "no-store"
    return response


def forbidden(request: Request) -> Response:
    """``403 Forbidden`` with no page content, but with the usual security headers."""
    return _secure_headers(request, PlainTextResponse("Forbidden", status_code=403))  # text-ok


async def security_middleware(request: Request, call_next: CallNext) -> Response:
    client = request.client.host if request.client else None
    if not client_allowed(client):
        return forbidden(request)
    if request.method not in SAFE_METHODS and not _same_origin(request):
        return forbidden(request)
    return _secure_headers(request, await call_next(request))
