"""The addresses another site sends the browser back to after a sign-in (API-010.a, API-010.b).

The session cookie is ``SameSite=Strict``, so the browser leaves it out of a request that another
site led to. Without a session, the address therefore answers a page that opens it again: that
request comes from autodo itself and carries the cookie. Still without one, the user logs in first.
"""

from __future__ import annotations

from html import escape
from urllib.parse import quote

from fastapi import Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

RETURNS = (
    "/api/office/connections/bank/back",
    "/api/office/connections/ai/openrouter/done",
)
AGAIN = "again"
"""Marks the second request, so that the page opens the address only once."""


def without_session(request: Request) -> Response:
    if AGAIN in request.query_params:
        here = f"{request.url.path}?{request.url.query}"
        return RedirectResponse(f"/login?next={quote(here, safe='/')}", status_code=303)
    url = request.url.include_query_params(**{AGAIN: "1"})
    target = escape(f"{url.path}?{url.query}")
    return HTMLResponse(
        '<!doctype html><meta name="color-scheme" content="light dark">'
        f'<meta http-equiv="refresh" content="0;url={target}">'
    )
